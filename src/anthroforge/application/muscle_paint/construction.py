"""Evaluate each proposal in private resource tables, including all branch seams."""

from dataclasses import dataclass, replace
from types import SimpleNamespace
from typing import Any

from anthroforge.core.junctions import members
from anthroforge.core.results import Port

from .. import (
    construction_policy,
    dependencies,
    guide_fibers,
    guide_paint,
    object_removal,
    shortcut_ownership,
    surface_evaluation,
)
from ..evaluation_results import accepted_result
from .layout import construct
from .model import identity


@dataclass
class Candidate:
    groups: list
    document: Any
    resources: Any
    surface: Any
    mesh: Any
    removed: set


def outsiders(doc, draft, key):
    owned = set(draft.generated) | {draft.membrane}
    users = set(doc.registry.consumers.get(key, ())) - owned
    links = members(doc.objects)
    for point in doc.object(key).points:
        users.update(r.curve for r in links.get(point.junction, ()) if r.curve not in owned)
    users.update(m.id for m in doc.mirrors.instances.values() if m.source == key)
    users.update(o.id for o in doc.objects if o.parent == key)
    users.update(c.id for c in doc.controls if c.follow == key)
    users.update(c.id for c in doc.controls if any(b.element.target == key for b in c.bindings))
    users.update(o.id for o in doc.objects if any(u.reference_frame == key for u in getattr(o, "inputs", ())))
    users.update(s.id for s in (*doc.shortcuts, *doc.driving_shortcuts) if key in shortcut_ownership.targets(doc, s))
    return users


def check_shared(doc, draft, changed):
    for key in changed:
        users = outsiders(doc, draft, key)
        if users:
            names = [getattr(doc.registry.records.get(k), "name", k) for k in sorted(users)]
            raise ValueError(f"{draft.name} cannot change shared {doc.object(key).name} used by {', '.join(names)}.")
        construction_policy.require_topology_edit(doc, key)


def dropped(doc, draft, curves):
    owned = set(draft.generated)
    unused = owned - curves.keys()
    retained = {k for k in unused if outsiders(doc, draft, k)}
    changed = {k for k in owned & curves.keys() if doc.object(k) != curves[k]}
    check_shared(doc, draft, changed)
    for key in retained:
        if any(p.junction for p in doc.object(key).points):
            raise ValueError(f"Keep shared junctions on {doc.object(key).name} or make the consumer independent.")
    return unused - retained


def updated(doc, changes, removed, links):
    result = [changes.get(o.id, o) for o in doc.objects if o.id not in removed]
    result.extend(item for k, item in changes.items() if k not in doc.registry.records)
    return replace(doc, objects=tuple(result), junctions=links)


def assemble(request, groups, junctions, surface):
    doc, draft = request.document, request.draft
    curves = {c.id: c for group in groups for c in group}
    removed = dropped(doc, draft, curves)
    links = tuple(j for j in doc.junctions if j.source.curve not in draft.generated)
    proposed = updated(doc, {**curves, surface.id: surface}, removed, links + junctions)
    return proposed, removed


def require_cleanup(session, candidate):
    from .. import object_operations

    graph = SimpleNamespace(document=candidate.document)
    for key in candidate.removed:
        old = object_operations.editable(session, key)
        object_removal.require_unbound(session, key)
        points = tuple(replace(p, junction="") for p in old.points)
        object_removal.require_removable(graph, replace(old, points=points))


def accepted_group(doc, resources, group, request):
    changes = {}
    for curve in group:
        if request.document.registry.records.get(curve.id) == curve:
            continue
        asset = guide_fibers.evaluate(request.mesh.engine, doc, resources, curve, request.cancel)
        ports = dependencies.ports(doc, Port(curve.id, "path"))
        key = identity()
        resources.paths[key] = asset
        changes[curve.id] = replace(curve, result=accepted_result(doc, curve, ports, key))
    return updated(doc, changes, set(), doc.junctions) if changes else doc


def evaluate(request, layout):
    groups, links, item = construct(request, layout)
    doc, removed = assemble(request, groups, links, item)
    resources = request.resources.snapshot()
    for group in groups:
        doc = accepted_group(doc, resources, group, request)
    engine = request.mesh.engine
    item = surface_evaluation.layout(engine, doc, resources, item, request.cancel)
    mesh = surface_evaluation.evaluate(engine, doc, resources, item, request.cancel)
    surface = guide_paint.accepted_surface(doc, item, identity())
    doc = updated(doc, {item.id: surface}, set(), doc.junctions)
    return Candidate(groups, doc, resources, surface, mesh, removed)
