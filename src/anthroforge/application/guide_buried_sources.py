"""Same-index enclosure fitting when an enclosed physical source emerges from another."""

import json
from typing import Any

import numpy as np

from anthroforge.core.mirroring import MirrorInstance
from anthroforge.native import construction

from . import guide_attachment_audit, guide_attachment_motion, skeletal_volumes, skin_avbd_capture


def bounds(points: Any) -> Any:
    return np.array([points.min(axis=0), points.max(axis=0)])


def encloses(box: Any, inner: Any) -> bool:
    return bool(np.all(inner[0] >= box[0]) and np.all(inner[1] <= box[1]))


def groups(faces: Any, count: int) -> Any:
    labels = np.arange(count)
    while True:
        minima = labels[faces].min(axis=1)
        next_labels = labels.copy()
        for corners in faces.T:
            np.minimum.at(next_labels, corners, minima)
        next_labels = next_labels[next_labels]
        if np.array_equal(next_labels, labels):
            return [np.flatnonzero(labels == key) for key in np.unique(labels)]
        labels = next_labels


def volumes(request: Any, inverse: Any) -> Any:
    table = skin_avbd_capture.indexed_surfaces(request.capture)
    source_volume: Any = skeletal_volumes.source_volume
    boxes = {}
    for key, record in table.items():
        _, points, faces, start = source_volume(request, record)
        used = points[np.unique(faces - start)]
        boxes[key] = bounds(guide_attachment_motion.apply(inverse, used))
    return boxes


def previous_bounds(payload: Any, sources: Any) -> Any:
    boxes, records, start = {}, [], 0
    for row in sources:
        end = start + row["vertices"]
        key = MirrorInstance(row["owner"], row["instance"]).id if row["instance"] else row["owner"]
        boxes[key] = bounds(payload.arrays["source_vertices"][start:end])
        records.append({"key": key, "frame": row["frame"]})
        start = end
    return boxes, records


def reference(request: Any, definition: Any, info: Any) -> Any:
    rows = info["sources"]
    if all("bounds" in row for row in rows):
        return (
            definition.arrays["vertices"],
            {r["key"]: np.asarray(r["bounds"]) for r in rows},
            info,
        )
    stage = request.document.guiding_surface.layers[0].stage
    payload = request.resources.skin[stage.data]
    if "source_vertices" not in payload.arrays:
        return None
    boxes, records = previous_bounds(payload, json.loads(payload.metadata)["sources"])
    return request.resources.meshes[stage.asset].mesh.array(0), boxes, dict(info, sources=records)


def assigned(parts: Any, points: Any, boxes: Any) -> Any:
    extents = [bounds(points[group]) for group in parts]
    owners: list[list[str]] = [[] for _ in parts]
    for key, box in boxes.items():
        candidates = [i for i, extent in enumerate(extents) if encloses(extent, box)]
        if len(candidates) != 1:
            return None
        owners[candidates[0]].append(key)
    return owners


def combined(keys: Any, boxes: Any) -> Any:
    return bounds(np.vstack([boxes[key] for key in keys]))


def families(keys: Any, boxes: Any) -> Any:
    result: dict[str, list[str]] = {}
    for key in keys:
        outer = [k for k in keys if encloses(boxes[k], boxes[key])]
        owner = max(outer, key=lambda k: (np.prod(boxes[k][1] - boxes[k][0]), k))
        result.setdefault(owner, []).append(key)
    return list(result.values())


def mapped(values: Any, old: Any, new: Any) -> Any:
    order = np.argsort(old)
    keys, targets = old[order], new[order]
    unique, rows = np.unique(keys, return_index=True)
    dest = targets[rows]
    if len(unique) < 2 or np.any(np.diff(dest) <= 0):
        return None
    if not np.allclose(np.interp(keys, unique, dest), targets, atol=1e-10, rtol=1e-12):
        return None
    i = np.clip(np.searchsorted(unique, values) - 1, 0, len(unique) - 2)
    return dest[i] + (values - unique[i]) * np.diff(dest)[i] / np.diff(unique)[i]


def fit_component(points: Any, groups: Any, before: Any, after: Any) -> Any:
    old = np.vstack([combined(keys, before) for keys in groups])
    new = np.vstack([combined(keys, after) for keys in groups])
    columns = [mapped(points[:, i], old[:, i], new[:, i]) for i in range(3)]
    return np.column_stack(columns) if all(c is not None for c in columns) else None


def relative_bounds(box: Any, outer: Any) -> Any:
    width = outer[1] - outer[0]
    return (box - outer[0]) / np.where(width > 0, width, 1.0)


def changed_family(keys: Any, before: Any, after: Any) -> bool:
    if len(keys) < 2:
        return False
    owner = max(keys, key=lambda k: (np.prod(before[k][1] - before[k][0]), k))
    return any(
        not np.allclose(
            relative_bounds(before[k], before[owner]),
            relative_bounds(after[k], after[owner]),
            atol=1e-10,
            rtol=1e-10,
        )
        for k in keys
        if k != owner
    )


def update_parts(
    mesh: Any, frame: Any, groups_and_keys: Any, points: Any, before: Any, after: Any
) -> Any:
    xyz, fitted_vertices = mesh.array(0).copy(), np.zeros(len(points), dtype=bool)
    for ids, keys in groups_and_keys:
        groups = families(keys, before)
        if any(changed_family(group, before, after) for group in groups):
            patch = fit_component(points[ids], groups, before, after)
            if patch is not None:
                xyz[ids] = guide_attachment_motion.apply(frame, patch)
                fitted_vertices[ids] = True
    return xyz, fitted_vertices


def fitted(request: Any, mesh: Any, definition: Any, basis: Any) -> Any:
    points, before, info = basis
    parts = groups(mesh.array(3), len(points))
    owners = assigned(parts, points, before)
    if owners is None:
        return None
    frame = guide_attachment_motion.common(request, definition, info)
    after = volumes(request, np.linalg.inv(frame))
    if before.keys() != after.keys():
        return None
    xyz, mask = update_parts(mesh, frame, zip(parts, owners, strict=True), points, before, after)
    if mask.any():
        return construction.deformed(mesh, xyz, request.cancel), mask
    return None


def corrected(request: Any, mesh: Any, definition: Any) -> Any:
    basis = reference(request, definition, json.loads(definition.metadata))
    if basis is None:
        return None
    boxes = basis[1]
    if not any(a != b and encloses(boxes[a], boxes[b]) for a in boxes for b in boxes):
        return None
    return fitted(request, mesh, definition, basis)


def clearance_vectors(mesh: Any) -> Any:
    points, faces = mesh.array(0), mesh.array(3)
    triangle = points[faces]
    edges = np.roll(triangle, 1, axis=1) - triangle
    face_normals = np.cross(edges[:, 1], edges[:, 2])
    normals, lengths = np.zeros_like(points), np.full(len(points), np.inf)
    for i, ids in enumerate(faces.T):
        np.add.at(normals, ids, face_normals)
        np.minimum.at(lengths, ids, np.linalg.norm(edges[:, i], axis=1))
    magnitude = np.linalg.norm(normals, axis=1)
    steps = np.divide(lengths, magnitude, out=np.zeros_like(lengths), where=magnitude > 0)
    return normals * steps[:, None]


def verified_fit(request: Any, mesh: Any, mask: Any) -> Any:
    try:
        return mesh, guide_attachment_audit.run(request, mesh)
    except guide_attachment_audit.ContainmentError:
        direction = clearance_vectors(mesh) * mask[:, None]
    for fraction in (0.125, 0.25, 0.5):
        xyz = mesh.array(0) + fraction * direction
        padded = construction.deformed(mesh, xyz, request.cancel)
        try:
            return padded, guide_attachment_audit.run(request, padded)
        except guide_attachment_audit.ContainmentError:
            if fraction == 0.5:
                raise


def audited(request: Any, mesh: Any, definition: Any) -> Any:
    try:
        return mesh, guide_attachment_audit.run(request, mesh)
    except guide_attachment_audit.ContainmentError:
        candidate = corrected(request, mesh, definition)
        if candidate is None:
            raise
    return verified_fit(request, *candidate)
