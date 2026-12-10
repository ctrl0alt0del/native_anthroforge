"""Resolve authored witnesses without rewriting their original positions."""

import json
from dataclasses import replace
from functools import lru_cache
from typing import Any
from weakref import WeakKeyDictionary

import numpy as np

from anthroforge.core.guide_landmarks import GuideLandmark
from anthroforge.native import guide_recovery, topology

_faces: WeakKeyDictionary = WeakKeyDictionary()


def face_id(mesh: Any, corners: Any) -> int:
    table = _faces.get(mesh)
    if table is None:
        table = {tuple(sorted(row)): i for i, row in enumerate(mesh.array(3).tolist())}
        _faces[mesh] = table
    return table[tuple(sorted(corners))]


@lru_cache(maxsize=32)
def sources(metadata: bytes) -> tuple[str, ...]:
    rows = json.loads(metadata).get("construction", {}).get("enclosures", ())
    return tuple(row["entity"] for row in rows)


def contributors(payload: Any, face: int) -> tuple[str, ...]:
    if payload is None or "face_contributors" not in payload.arrays:
        return ()
    row = payload.arrays["face_contributors"][face]
    return tuple(key for i, key in enumerate(sources(payload.metadata)) if int(row[i//64]) & (1 << (i%64)))


def patch_contributors(payload: Any, faces: Any) -> tuple[str, ...]:
    if payload is None or "face_contributors" not in payload.arrays or not len(faces):
        return ()
    mask = np.bitwise_or.reduce(payload.arrays["face_contributors"][faces], axis=0)
    return tuple(key for i, key in enumerate(sources(payload.metadata)) if int(mask[i // 64]) & (1 << (i % 64)))


def compatible(payload: Any, keys: Any, mesh: Any) -> Any:
    result = np.ones(mesh.counts[3], dtype=bool)
    order = sources(payload.metadata) if payload else ()
    for key in keys:
        if key not in order:
            raise ValueError("The landmark's physical SCP contributor is missing. Repair landmark.")
        i = order.index(key)
        result &= (payload.arrays["face_contributors"][:, i//64] & np.uint64(1 << (i%64))) != 0
    return result


@lru_cache(maxsize=32)
def guide_frame(metadata: bytes) -> tuple[float, ...]:
    return tuple(json.loads(metadata).get("guide_frame", ()))


def reference_triangle(old: Any, hit: GuideLandmark, payload: Any) -> Any:
    triangle = old.array(0)[list(hit.corners)]
    frame = guide_frame(payload.metadata) if payload else ()
    if not hit.guide_frame or not frame or frame == hit.guide_frame:
        return triangle
    before = np.asarray(hit.guide_frame).reshape(4, 4)
    after = np.asarray(frame).reshape(4, 4)
    change = np.linalg.solve(before.T, after.T).T
    return triangle @ change[:3, :3].T + change[:3, 3]


def identified(asset: str, mesh: Any, payload: Any, corners: Any, weights: Any, layer: str = "root") -> GuideLandmark:
    ids = tuple(map(int, corners))
    xyz = np.asarray(weights) @ mesh.array(0)[list(ids)]
    owners = contributors(payload, face_id(mesh, ids))
    return GuideLandmark(asset, ids, tuple(map(float, weights)), tuple(map(float, xyz)), owners, guide_frame(payload.metadata) if payload else (), layer)


def resolve(stage: Any, resources: Any, hit: GuideLandmark, cancel: int = 0) -> GuideLandmark:
    current, _ = material_match(stage, resources, hit, cancel)
    return current


def material_match(stage: Any, resources: Any, hit: GuideLandmark, cancel: int = 0) -> Any:
    """Return the matched point and, only across remeshing, its reference triangle."""
    if hit.asset == stage.asset:
        return hit, None
    old = resources.meshes[hit.asset].mesh
    target = resources.meshes[stage.asset].mesh
    payload = resources.skin.get(stage.data)
    if hit.construction_generation:
        return recorded_match(stage, resources, hit, target, payload, cancel)
    triangle = reference_triangle(old, hit, payload)
    mask = compatible(payload, hit.contributors, target)
    if retained_face(target, hit, triangle, mask) or (topology.same_topology(old, target, cancel) and mask[face_id(target, hit.corners)]):
        return identified(stage.asset, target, payload, hit.corners, hit.weights, hit.layer), None
    return remeshed(stage, hit, target, payload, triangle, mask, cancel), triangle


def retained_face(target: Any, hit: GuideLandmark, triangle: Any, mask: Any) -> bool:
    try:
        face = face_id(target, hit.corners)
    except KeyError:
        return False
    current = target.array(0)[list(hit.corners)]
    scale = max(1.0, float(np.max(np.abs(triangle))))
    return bool(mask[face] and np.max(np.abs(current - triangle)) <= 16 * np.finfo(float).eps * scale)


def remeshed(stage: Any, hit: GuideLandmark, target: Any, payload: Any, triangle: Any, mask: Any, cancel: int) -> Any:
    position = np.asarray(hit.weights) @ triangle
    normal, scale = support(triangle)
    face, weights = guide_recovery.locate(target, mask, position, normal, scale, cancel)
    current = identified(stage.asset, target, payload, target.array(3)[face], weights, hit.layer)
    if not hit.contributors and np.linalg.norm(np.subtract(current.position, position)) > scale*1e-8:
        raise ValueError("Guide ancestry unavailable at this landmark. Repair landmark.")
    return current


def support(vertices: Any) -> tuple[Any, float]:
    edges = vertices - np.roll(vertices, 1, axis=0)
    normal = np.cross(edges[0], edges[1])
    length = np.linalg.norm(normal)
    if length == 0:
        raise ValueError("The authored landmark belongs to a collapsed face. Repair landmark.")
    return normal / length, float(max(np.linalg.norm(edges, axis=1)))


def generation(stage):
    return getattr(stage, "construction_generation", "") or getattr(stage, "attachment", "") or stage.asset


def captured(stage: Any, mesh: Any, payload: Any, corners: Any, weights: Any, layer: str) -> Any:
    from .fiber_trace import domain

    value = identified(stage.asset, mesh, payload, corners, weights, layer)
    return replace(value, construction_generation=generation(stage), indexed_domain=domain(mesh))


def recorded_match(stage, resources, hit, target, payload, cancel):
    from .fiber_trace import domain

    if generation(stage) == hit.construction_generation:
        if domain(target) != hit.indexed_domain:
            raise ValueError("The guiding surface changed its indexed domain. Rebuild the guide.")
        return captured(stage, target, payload, hit.corners, hit.weights, hit.layer), None
    triangle = reference_triangle(resources.meshes[hit.asset].mesh, hit, payload)
    mask = compatible(payload, hit.contributors, target)
    result = remeshed(stage, hit, target, payload, triangle, mask, cancel)
    return captured(stage, target, payload, result.corners, result.weights, hit.layer), triangle
