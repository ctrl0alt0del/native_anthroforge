"""Experimental indexed-vertex frames; fixed at capture and excluded from app defaults."""

import numpy as np
from scipy.spatial import cKDTree

from anthroforge.native import point_attachments


def world_vertices(source):
    matrix = np.asarray(source.frame).reshape(4, 4)
    return source.mesh.array(0) @ matrix[:3, :3].T + matrix[:3, 3]


def vertex_triangles(mesh, vertices):
    faces = mesh.array(3)
    first = np.full(mesh.counts[0], len(faces), np.int32)
    np.minimum.at(first, faces.ravel(), np.repeat(np.arange(len(faces)), 3))
    if np.any(first[vertices] == len(faces)):
        raise ValueError("Additional attachment vertex has no surface triangle.")
    return faces[first[vertices]]


def bindings(engine, source, vertices, points):
    records = np.zeros((len(vertices), 28))
    records[:, :3] = vertex_triangles(source.mesh, vertices)
    records[:, 3:6] = records[:, :3] == vertices[:, None]
    return capture_offsets(engine, source, records, points)


def capture_offsets(engine, source, records, points):
    matrices = resolve(engine, source, records).reshape(-1, 4, 4)
    records[:, 15:18] = np.einsum('nji,nj->ni', matrices[:, :3, :3], points - matrices[:, :3, 3])
    restored = resolve(engine, source, records)
    error = float(np.max(np.abs(restored[:, [3, 7, 11]] - points)))
    if error > 1e-10:
        raise ValueError("Additional frame failed to reproduce its capture point.")
    return records, error


def resolve(engine, source, records):
    targets = np.zeros(len(records), np.int32)
    return point_attachments.resolve(
        engine, [source.mesh.handle], [source.frame], targets, records
    )


def neighbors(source, arrays, target, radius):
    world = world_vertices(source)
    used = np.unique(source.mesh.array(3))
    selected = np.flatnonzero(arrays["targets"] == target)
    locations = arrays["vertices"][arrays["point_ids"][selected]]
    nearby = cKDTree(world[used]).query_ball_point(locations, radius)
    pairs = [(selected[i], used[v]) for i, group in enumerate(nearby) for v in sorted(group)]
    return world, np.asarray(pairs, np.int32).reshape(-1, 2)


def distinct_pairs(world, pairs, arrays):
    records = arrays["bindings"][pairs[:, 0]]
    anchors = np.einsum('nkj,nk->nj', world[records[:, :3].astype(int)], records[:, 3:6])
    different = np.linalg.norm(world[pairs[:, 1]] - anchors, axis=1) > 1e-10
    return pairs[different]


def additional(engine, source, arrays, target, radius, power=1, gain=1):
    if not np.isfinite([radius, power, gain]).all() or min(radius, power, gain) <= 0:
        raise ValueError("Additional frame radius, falloff power and gain must be positive.")
    world, pairs = neighbors(source, arrays, target, radius)
    pairs = distinct_pairs(world, pairs, arrays)
    if not len(pairs):
        return None, dict(added=0, capture_error=0)
    ids = arrays["point_ids"][pairs[:, 0]]
    points = arrays["vertices"][ids]
    distances = np.linalg.norm(world[pairs[:, 1]] - points, axis=1)
    records, error = bindings(engine, source, pairs[:, 1], points)
    weights = gain * np.maximum(0, 1 - distances / radius) ** power
    batch = dict(point_ids=ids, targets=np.full(len(ids), target), bindings=records,
                 weights=weights, references=points)
    return batch, dict(added=len(ids), capture_error=error, weight_sum=float(weights.sum()))
