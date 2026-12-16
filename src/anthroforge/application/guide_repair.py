"""Reviewed, all-or-nothing reassignment of connected authored constructions."""
from dataclasses import dataclass, replace
from uuid import uuid4

import numpy as np

from anthroforge.core.fibers import AttachedCurve, FiberEdit
from anthroforge.core.object_outputs import output
from anthroforge.core.results import Port
from anthroforge.core.tissues import TissueVCP
from anthroforge.native.mesh import NativeCancellation

from . import (
    candidate_dependencies,
    dependent_tasks,
    guide_bindings,
    guide_landmarks,
    guide_layers,
    guide_retirement,
    object_revisions,
)
from .assembly_layers import projected_source
from .candidate_evaluation import EvaluationContext
from .object_frames import Frames


@dataclass(frozen=True)
class Review:
    document: object
    checkpoint: str
    token: str
    groups: tuple
    replacements: dict


def connected(document):
    ids = {i for o in document.guiding_surface.orphans for i in o.objects}
    edges = {i: ids.intersection(document.registry.consumers.get(i, ())) for i in ids}
    for source, children in edges.items():
        for target in tuple(children):
            edges[target].add(source)
    while ids:
        group, pending = set(), [min(ids)]
        while pending:
            key = pending.pop()
            group.add(key)
            pending.extend(edges[key] - group)
        ids -= group
        yield tuple(sorted(group))


def describe(document):
    return [dict(id=keys[0], objects=keys, names=[document.object(k).name for k in keys])
            for keys in connected(document)]


def preview(session, checkpoint, targets, corrections=None):
    doc = session.document
    guide_layers.require_hit(session, checkpoint)
    requested = set(targets)
    groups = [g for g in describe(doc) if requested.intersection(g["objects"])]
    known = {key for group in groups for key in group["objects"]}
    if not groups or (requested | set(corrections or ())) - known:
        raise ValueError("Choose detached constructions from this project.")
    updates = {}
    for group in groups:
        project(session, group, updates, checkpoint, corrections or {})
    review = Review(doc, checkpoint, uuid4().hex, tuple(groups), updates)
    session.guide_move.repair = review
    return status(session)


def captured_positions(doc, group):
    return {key: points for old in doc.guiding_surface.orphans
            for key, points in old.positions if key in group["objects"]}


def project(session, group, updates, destination, corrections):
    local = {}
    group.update(landmarks=captured_positions(session.document, group), error="")
    try:
        for key in group["objects"]:
            item = session.document.object(key)
            if isinstance(item, TissueVCP) and key not in group["landmarks"]:
                continue
            local[key], hits = projected(session, item, destination, corrections.get(key))
            group["landmarks"][key] = [h.position for h in hits]
        validate_group(session, destination, group["objects"], local)
        updates.update(local)
    except (ValueError, TypeError, KeyError, RuntimeError) as error:
        group["error"] = str(error) or "Check the projected landmarks."


def projected(session, item, dest, corrections):
    doc = session.document
    old = next(o for o in doc.guiding_surface.orphans if item.id in o.objects)
    points = dict(old.positions).get(item.id, ())
    if corrections is not None and len(corrections) != len(points):
        raise ValueError("Supply one corrected position per landmark.")
    if not points:
        return object_revisions.authored(item, replace(item, support_layer=dest)), ()
    values = coordinates(points, corrections)
    hits = guide_landmarks.snap(doc, session.resources, values, layer=dest)
    frame = Frames(session.engine, doc).world(item.id)
    if isinstance(item, AttachedCurve):
        return fiber(item, old.id, dest, hits, frame), hits
    return projected_source(item, hits, frame), hits


def coordinates(points, corrections):
    values = np.asarray(points if corrections is None else corrections, dtype=float)
    if values.shape != (len(points), 3) or not np.isfinite(values).all():
        raise ValueError("Supply three finite coordinates per landmark.")
    return values


def fiber(item, old, dest, hits, frame):
    moved = guide_bindings.moved(item, old, dest)
    ids = [b.point for b in item.bindings if b.target == old]
    inverse = np.linalg.inv(np.asarray(frame).reshape(4, 4))
    positions = {k: tuple(inverse[:3, :3] @ h.position + inverse[:3, 3])
        for k, h in zip(ids, hits, strict=True)}
    points = tuple(replace(p, position=positions[p.id]) if p.id in positions else p
        for p in moved.points)
    refs = tuple(s.reference for s in moved.supports)
    edit = FiberEdit(item.result.asset, refs, tuple(ids), frozen_baseline=True)
    return object_revisions.authored(item, replace(moved, points=points, edit=edit))


def status(session):
    review = getattr(session.guide_move, "repair", None)
    if review is None or review.document is not session.document:
        return {}
    return dict(checkpoint=review.checkpoint, token=review.token, groups=review.groups)


def cancel(session):
    session.guide_move.repair = None


def commit(session, token, approved):
    doc = session.document
    if not token or status(session).get("token") != token:
        raise ValueError("The project changed. Review the projection again.")
    review = session.guide_move.repair
    guide_layers.require_hit(session, review.checkpoint)
    groups = [g for g in review.groups if g["id"] in approved and not g["error"]]
    if not groups or {g["id"] for g in groups} != set(approved):
        raise ValueError("Approve only complete, valid groups.")
    keys = {k for g in groups for k in g["objects"]}
    guide = repaired_guide(doc, keys, review.checkpoint)
    changes = {k: value for k, value in review.replacements.items() if k in keys}
    install(session, guide, changes)
    cancel(session)


def repaired_guide(doc, keys, dest):
    remaining = set(doc.registry.records) - keys
    orphans = tuple(r for o in doc.guiding_surface.orphans
        if (r := guide_retirement.retain(o, remaining)))
    guide = replace(doc.guiding_surface, orphans=orphans)
    if any(isinstance(doc.object(k), TissueVCP) for k in keys):
        return guide.with_successor(dest)
    return guide


def install(session, guide, changes):
    doc = session.document
    ports = set().union(*(object_revisions.changed_ports(doc.object(k), v)
        for k, v in changes.items()))
    objects = tuple(changes.get(o.id, o) for o in doc.objects)
    session.scheduler.invalidate_ports(ports)
    session.replace_document(objects=objects, guiding_surface=guide)
    dependent_tasks.changed(session, ports, published=False)


def validate_group(session, destination, group, local):
    doc = session.document
    guide = repaired_guide(doc, set(group), destination)
    objects = tuple(local.get(o.id, o) for o in doc.objects)
    working = replace(doc, objects=objects, guiding_surface=guide)
    resources = session.resources.snapshot()
    cancel = NativeCancellation(session.engine)
    context = EvaluationContext(session.engine, working, resources, session.preferences.value,
                                cancel, session.profiler, doc)
    seeds = {Port(key, output(item)) for key, item in local.items() if not isinstance(item, TissueVCP)}
    candidate_dependencies.evaluate(context, seeds, restrict=set(group))
    if context.failed:
        raise ValueError(context.findings[0].message)
