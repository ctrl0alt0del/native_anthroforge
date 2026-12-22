"""Compose tissue material displacement on a frozen SCP shell and publish only audited results."""

import json
from dataclasses import replace
from functools import partial
from typing import Any
from uuid import uuid4

import numpy as np

from anthroforge.core import skin_avbd_settings, skin_sources
from anthroforge.core.guide_clearance import DISPLACEMENT_VERSION, Lengths
from anthroforge.core.mesh_normals import vertex_normals
from anthroforge.native import construction, guide_displacement

from . import (
    guide_attachment_audit,
    guide_audit,
    guide_contributions,
    guide_correspondence,
    guide_displacement_pose,
    guide_edit_region,
    guide_folds,
    guide_landmarks,
    guide_overlap,
    guide_tissue_constraints,
    skin_assets,
    skin_capture,
)
from .skin_results import ComputedStage


def skeleton(engine: Any, doc: Any, resources: Any, cancel: int, sources=()) -> tuple[Any, Any]:
    rows = [skin_capture.surface(engine, doc, resources, s) for s in skin_sources.contributors(doc) if s.kind=="SCP"]
    if sources:
        from .skin_avbd_capture import identity
        table = {identity(r.identity): r for r in rows}
        rows = [table[k] for k in sources]
    root = rows[0] if sources else root_source(doc, rows)
    vertices = guide_contributions.transform(root.frame, root.mesh.array(0))
    low, high = vertices.min(0), vertices.max(0)
    cfg = skin_avbd_settings.decode(doc.guiding_surface.draft_settings.configuration("AVBD"))
    frame = json.loads(cfg.plan).get("normalization", [*((low+high)/2), np.linalg.norm(high-low)])
    bones = [bone_surface(r) for r in rows]
    return bones, frame


def bone_surface(row: Any) -> Any:
    vertices = guide_contributions.transform(row.frame, row.mesh.array(0))
    triangles = row.mesh.array(3)
    # Enclosure and clearance both consume the indexed surface of the SCP.
    used = np.flatnonzero(np.bincount(triangles.ravel(), minlength=len(vertices)))
    if len(used) == len(vertices):
        return vertices, triangles, 0
    return vertices[used], np.searchsorted(used, triangles), 0


def root_source(doc: Any, rows: Any) -> Any:
    from . import skin_stage_policy
    from .skin_avbd_capture import identity

    table = {identity(row.identity): (row.identity,) for row in rows}
    ordered, _ = skin_stage_policy.ordered_sources(doc, table)
    config = skin_avbd_settings.decode(doc.guiding_surface.draft_settings.configuration("AVBD"))
    bones = json.loads(config.plan).get("bones") or [{"id": ordered[0][0]}]
    return next(row for row in rows if identity(row.identity) == bones[0]["id"])


def field(guide: Any, row: Any, cache: Any, lengths: Lengths, cancel: int) -> Any:
    if row.key in cache:
        signature, indices, motion = cache[row.key]
        if signature == row.signature:
            return indices, motion
    return guide_displacement.motion(guide, row.mesh, row.base, row.faces, lengths, cancel)


def cached(resources: Any, stage: Any, key: str) -> dict[str, Any]:
    data = resources.skin.get(stage.data)
    if not data:
        return {}
    metadata = json.loads(data.metadata)
    # Expansion also moves the surrounding guide outside the per-peer editable mask.
    if metadata.get("audit", {}).get("filled_expansion"):
        return {}
    if metadata.get("guide") != key or metadata.get("displacement_version") != DISPLACEMENT_VERSION:
        return {}
    return {row["key"]: (row["signature"], data.arrays[f"indices{i}"], data.arrays[f"motion{i}"])
            for i,row in enumerate(metadata.get("fields", ()))}


def compose(guide: Any, tissues: Any, cache: Any, lengths: Lengths, cancel: int) -> Any:
    preferred = np.zeros_like(guide.array(0))
    active = np.zeros(len(preferred), dtype=bool)
    scores = np.full(len(active), -np.inf)
    arrays = {}
    normals = vertex_normals(guide.array(0), guide.array(3))
    for i,row in enumerate(tissues):
        ids, delta = field(guide, row, cache, lengths, cancel)
        advance = np.einsum("ij,ij->i", delta, normals[ids])
        take = advance > scores[ids]
        preferred[ids[take]], scores[ids[take]] = delta[take], advance[take]
        active[ids] = True
        arrays.update({f"indices{i}": ids, f"motion{i}": delta})
    return preferred, active, arrays


def displaced(
    guide: Any, rows: Any, previous: Any, retained: Any, lengths: Lengths, cancel: int
) -> Any:
    motion, active, arrays = compose(guide, rows, previous, lengths, cancel)
    dirty = guide_edit_region.changed(guide, rows, arrays, previous) if retained else active
    positions = (retained if retained else guide).array(0).copy()
    positions[dirty] = guide.array(0)[dirty] + motion[dirty]
    editable = active & dirty
    return positions, editable, arrays


def checked(guide, rows, positions, editable, lengths, cancel, inspect):
    mesh = construction.deformed(guide, positions, cancel)
    try:
        return mesh, inspect(mesh)
    except guide_attachment_audit.Fold as error:
        active = guide_folds.repair(guide, positions, editable, error.pairs, cancel)
        evidence = dict(pairs=len(error.pairs), vertices=int(active.sum()))
    guide_displacement.correct(guide, [r.mesh for r in rows], active, lengths, positions, cancel)
    mesh = construction.deformed(guide, positions, cancel)
    report = inspect(mesh)
    report["fold_repair"] = evidence
    return mesh, report


def support_records(rows: Any, skeletal: Any) -> list[dict[str, Any]]:
    return [dict(key=row.key, owner=row.owner, signature=row.signature,
                 contributors=guide_correspondence.patch_contributors(skeletal, row.faces)) for row in rows]


def evaluate(engine: Any, doc: Any, resources: Any, cancel: int, target: str) -> ComputedStage:
    from . import guide_layers

    parent = guide_layers.parent(doc, target)
    if doc.guiding_surface.layer(target).fill:
        from .studio.fill import compute
        return compute(engine, doc, resources, cancel, target)
    key, guide = guide_landmarks.mesh(doc, resources, parent.id)
    rows = guide_contributions.for_layer(engine, doc, resources, parent, cancel)
    if not rows:
        return ComputedStage(guide, resources.skin[parent.stage.data],
                             construction_generation=parent.stage.construction_generation or parent.stage.asset)
    step = doc.guiding_surface.layer(target)
    return audited(engine, doc, resources, parent, rows, step, cancel)


def lower_tissues(engine: Any, doc: Any, resources: Any, support: str, cancel: int) -> list[Any]:
    lower = []
    for row in doc.guiding_surface.layers[:doc.guiding_surface.index(support)]:
        lower.extend(guide_contributions.for_layer(engine, doc, resources, row, cancel))
    return lower


def margin(base, lengths):
    if not base.prefix:
        return lengths
    return Lengths(lengths.clearance + 60e-6, lengths.movement)


def audited(engine, doc, resources, parent, rows, step, cancel) -> ComputedStage:
    prefix = doc.guiding_surface.layers[:doc.guiding_surface.index(parent.id)+1]
    base = next(r for r in reversed(prefix) if r.enclosure)
    bones, frame = skeleton(engine, doc, resources, cancel, base.sources)
    lower = lower_tissues(engine, doc, resources, parent.id, cancel)
    warnings = guide_overlap.assess(doc, rows, lower, frame[3])
    lengths = Lengths.from_extent(frame[3])
    inspect = partial(guide_audit.run, engine, bones=bones, tissues=[*rows, *lower],
                      frame=frame, clearance=lengths.clearance, cancel=cancel)
    mesh, report, arrays, identity = raised_surface(
        doc, resources, parent, step, rows, margin(base, lengths), cancel, inspect, lower)
    mesh, report = ensure_continuation(parent, mesh, report, bones, inspect, cancel)
    report["peer_overlaps"] = warnings
    result = layer_result(doc, resources, parent.stage.asset, mesh, arrays, rows, report)
    return replace(result, construction_generation=identity)


def checked_layers(evaluate, parent, lower, inspect, cancel):
    from . import guide_fill_clearance

    try:
        return evaluate(inspect)
    except guide_audit.TissueContact as error:
        if not parent.fill or not any(row is error.tissue for row in lower):
            raise
        if set(error.failures) - {"outside", "crossing_faces", "within_clearance_faces"}:
            raise
        # A transported span can contact an earlier panel between its attachments.
        return guide_fill_clearance.lower_contact(error.candidate, error.tissue, cancel, inspect)


def ensure_continuation(parent, mesh, report, bones, inspect, cancel):
    if parent.fill and not report["bones"].get("strict_valid", True):
        from . import guide_fill_clearance
        return guide_fill_clearance.strict(mesh, bones, inspect, cancel, report)
    return mesh, report


def raised_surface(doc, resources, parent, step, rows, lengths, cancel, inspect, lower):
    moved = guide_displacement_pose.transported(doc, resources, parent, step, rows, cancel)
    if moved is not None:
        mesh, arrays = moved
        return mesh, inspect(mesh), arrays, step.id
    guide = resources.meshes[parent.stage.asset].mesh
    previous = cached(resources, step.stage, parent.stage.asset)
    retained = resources.meshes[step.stage.asset].mesh if previous else None
    xyz, mask, arrays = displaced(guide, rows, previous, retained, lengths, cancel)
    evaluate = partial(checked_support, parent, guide, rows, xyz, mask, lengths, cancel)
    mesh, report = checked_layers(evaluate, parent, lower, inspect, cancel)
    same = guide_displacement_pose.same_material(resources, parent, step, rows, mesh)
    return mesh, report, arrays, step.id if same else uuid4().hex


def checked_support(parent, guide, rows, xyz, mask, lengths, cancel, inspect):
    try:
        if np.any(mask):
            guide_displacement.correct(guide, [r.mesh for r in rows], mask, lengths, xyz, cancel)
        return checked(guide, rows, xyz, mask, lengths, cancel, inspect)
    except (guide_attachment_audit.Fold, guide_displacement.Stalled) as cause:
        if not parent.fill:
            raise
        from . import guide_fill_clearance
        mesh, report = guide_fill_clearance.corrected(guide, rows, cancel, inspect)
        report["filled_expansion"]["trigger"] = type(cause).__name__
        return mesh, report


def layer_result(doc: Any, resources: Any, key: str, mesh: Any, arrays: Any, rows: Any, report: Any) -> ComputedStage:
    parent = next(r for r in doc.guiding_surface.layers if r.stage.asset == key)
    root = resources.skin[parent.stage.data]
    guide_tissue_constraints.capture(rows, arrays)
    metadata = json.loads(root.metadata)
    info = {k: metadata[k] for k in ("construction", "guide_frame") if k in metadata}
    for key_name in ("face_contributors", "vertex_origins"):
        if key_name in root.arrays:
            arrays[key_name] = root.arrays[key_name]
    fields = support_records(rows, root)
    info.update(kind="raised_guide", guide=key, fields=fields, audit=report,
                displacement_version=DISPLACEMENT_VERSION)
    products = mirror_products(rows, arrays)
    return ComputedStage(mesh, skin_assets.create(arrays, info), mirror_meshes=products)


def mirror_products(rows, arrays):
    from . import vcp_mirror_assets

    products = {}
    for row in rows:
        if row.mirror_meshes:
            key = vcp_mirror_assets.key(row.signature, "TISSUE_FINAL")
            arrays["base_"+key], arrays["faces_"+key] = row.mirror_base, np.asarray(row.faces)
            products.update(row.mirror_meshes)
            arrays.update(row.mirror_captures)
    return products
