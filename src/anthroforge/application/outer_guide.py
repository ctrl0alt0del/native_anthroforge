"""Compose tissue material displacement on a frozen SCP shell and publish only audited results."""

import json
from typing import Any

import numpy as np

from anthroforge.core import skin_avbd_settings, skin_sources
from anthroforge.core.guide_clearance import DISPLACEMENT_VERSION, Lengths
from anthroforge.native import construction, guide_displacement

from . import (
    guide_audit,
    guide_contributions,
    guide_correspondence,
    guide_edit_region,
    guide_landmarks,
    skin_assets,
    skin_capture,
)
from .skin_results import ComputedStage


def skeleton(engine: Any, doc: Any, resources: Any, cancel: int) -> tuple[Any, Any]:
    rows = [skin_capture.surface(engine, doc, resources, s) for s in skin_sources.contributors(doc) if s.kind=="SCP"]
    root = root_source(doc, rows)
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
    if metadata.get("guide") != key or metadata.get("displacement_version") != DISPLACEMENT_VERSION:
        return {}
    return {row["key"]: (row["signature"], data.arrays[f"indices{i}"], data.arrays[f"motion{i}"])
            for i,row in enumerate(metadata.get("fields", ()))}


def compose(guide: Any, tissues: Any, cache: Any, lengths: Lengths, cancel: int) -> Any:
    preferred = np.zeros_like(guide.array(0))
    active = np.zeros(len(preferred), dtype=bool)
    scores = np.full(len(active), -np.inf)
    arrays = {}
    normals = vertex_normals(guide)
    for i,row in enumerate(tissues):
        ids, delta = field(guide, row, cache, lengths, cancel)
        advance = np.einsum("ij,ij->i", delta, normals[ids])
        take = advance > scores[ids]
        preferred[ids[take]], scores[ids[take]] = delta[take], advance[take]
        active[ids] = True
        arrays.update({f"indices{i}": ids, f"motion{i}": delta})
    return preferred, active, arrays


def vertex_normals(mesh: Any) -> Any:
    vertices, triangles = mesh.array(0), mesh.array(3)
    face = np.cross(vertices[triangles[:,1]]-vertices[triangles[:,0]], vertices[triangles[:,2]]-vertices[triangles[:,0]])
    result = np.zeros_like(vertices)
    for corner in triangles.T:
        np.add.at(result,corner,face)
    return result / np.maximum(np.linalg.norm(result, axis=1, keepdims=True),np.finfo(float).tiny)


def displaced(
    guide: Any, rows: Any, previous: Any, retained: Any, lengths: Lengths, cancel: int
) -> Any:
    motion, active, arrays = compose(guide, rows, previous, lengths, cancel)
    dirty = guide_edit_region.changed(guide, rows, arrays, previous) if retained else active
    positions = (retained if retained else guide).array(0).copy()
    positions[dirty] = guide.array(0)[dirty] + motion[dirty]
    editable = active & dirty
    if np.any(editable):
        tissues = [row.mesh for row in rows]
        guide_displacement.correct(guide, tissues, editable, lengths, positions, cancel)
    return construction.deformed(guide, positions, cancel), arrays


def support_records(rows: Any, skeletal: Any) -> list[dict[str, Any]]:
    return [dict(key=row.key, owner=row.owner, signature=row.signature,
                 contributors=guide_correspondence.patch_contributors(skeletal, row.faces)) for row in rows]


def evaluate(engine: Any, doc: Any, resources: Any, cancel: int, target: str) -> ComputedStage:
    from . import guide_layers

    parent = guide_layers.parent(doc, target)
    key, guide = guide_landmarks.mesh(doc, resources, parent.id)
    rows = guide_contributions.for_layer(engine, doc, resources, parent, cancel)
    if not rows:
        return ComputedStage(guide, resources.skin[parent.stage.data],
                             construction_generation=parent.stage.construction_generation or parent.stage.asset)
    stage = doc.guiding_surface.layer(target).stage
    previous = cached(resources, stage, key)
    retained = resources.meshes[stage.asset].mesh if previous else None
    return audited(engine, doc, resources, parent, rows, previous, retained, cancel)


def lower_tissues(engine: Any, doc: Any, resources: Any, support: str, cancel: int) -> list[Any]:
    lower = []
    for row in doc.guiding_surface.layers[:doc.guiding_surface.index(support)]:
        lower.extend(guide_contributions.for_layer(engine, doc, resources, row, cancel))
    return lower


def audited(engine: Any, doc: Any, resources: Any, parent: Any, rows: Any, previous: Any, retained: Any, cancel: int) -> ComputedStage:
    from . import guide_overlap

    guide = resources.meshes[parent.stage.asset].mesh
    bones, frame = skeleton(engine, doc, resources, cancel)
    lower = lower_tissues(engine, doc, resources, parent.id, cancel)
    warnings = guide_overlap.assess(doc, rows, lower, frame[3])
    lengths = Lengths.from_extent(frame[3])
    mesh, arrays = displaced(guide, rows, previous, retained, lengths, cancel)
    report = guide_audit.run(engine, mesh, bones, [*rows, *lower], frame, lengths.clearance, cancel)
    report["peer_overlaps"] = warnings
    from dataclasses import replace
    result = layer_result(doc, resources, parent.stage.asset, mesh, arrays, rows, report)
    return replace(result, construction_generation=parent.stage.construction_generation or parent.stage.asset)


def layer_result(doc: Any, resources: Any, key: str, mesh: Any, arrays: Any, rows: Any, report: Any) -> ComputedStage:
    root = resources.skin[doc.guiding_surface.layers[0].stage.data]
    metadata = json.loads(root.metadata)
    info = {k: metadata[k] for k in ("construction", "guide_frame") if k in metadata}
    if "face_contributors" in root.arrays:
        arrays["face_contributors"] = root.arrays["face_contributors"]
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
