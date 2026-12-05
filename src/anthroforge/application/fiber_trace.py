"""Capture the actual solver trace, then resolve its material frames on each guide publication."""

from dataclasses import dataclass
from hashlib import sha256
from weakref import WeakKeyDictionary

import numpy as np

from anthroforge.native import paths, surface_poses


@dataclass(frozen=True)
class Trace:
    generation: str
    domain: str
    records: np.ndarray
    normal: np.ndarray
    tangent: np.ndarray
    parameters: np.ndarray


_domains = WeakKeyDictionary()


def domain(mesh):
    if mesh not in _domains:
        digest = sha256(mesh.array(3).tobytes()).hexdigest()
        _domains[mesh] = f"{mesh.counts[0]}:{digest}"
    return _domains[mesh]


def unit(vectors):
    lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
    if np.any(lengths <= np.finfo(float).tiny):
        raise ValueError("A guide path frame is degenerate.")
    return vectors / lengths


def barycentric(corners, positions):
    a, b, c = corners.transpose(1, 0, 2)
    u, v, delta = b - a, c - a, positions - a
    n = np.cross(u, v)
    denom = np.einsum("ij,ij->i", n, n)
    if np.any(denom == 0):
        raise ValueError("The traced guide triangle is degenerate.")
    y = np.einsum("ij,ij->i", np.cross(delta, v), n) / denom
    z = np.einsum("ij,ij->i", np.cross(u, delta), n) / denom
    weights = np.column_stack((1 - y - z, y, z))
    if weights.min() < -1e-6:
        raise ValueError("The path sample lies outside its traced face.")
    return weights


def records(mesh, path, faces, world):
    faces = np.asarray(faces)
    if faces.shape != (path.count - int(not path.closed),) or np.any((faces < 0) | (faces >= mesh.counts[3])):
        raise ValueError("The geodesic needs one valid face per path segment.")
    per_sample = faces if path.closed else np.append(faces, faces[-1])
    corners = mesh.array(3)[per_sample]
    xyz = path.array()[:, :3] @ world[:3, :3].T + world[:3, 3]
    result = np.zeros((len(xyz), 28))
    result[:, :3] = corners
    result[:, 3:6] = barycentric(mesh.array(0)[corners], xyz)
    return result


def capture(mesh, path, faces, frame, generation, cancel):
    world = np.asarray(frame).reshape(4, 4)
    binding = records(mesh, path, faces, world)
    poses = surface_poses.resolve(mesh.array(0), binding, cancel)
    samples = path.array()
    untilted = roll(samples[:, 6:9], samples[:, 3:6], -samples[:, 10])
    normal = unit(untilted @ world[:3, :3].T)
    basis = poses[:, :3, :3]
    local = np.einsum("nji,nj->ni", basis, normal)
    tangent = np.einsum("nji,nj->ni", basis, unit(samples[:, 3:6] @ world[:3, :3].T))
    return Trace(generation, domain(mesh), binding, local, tangent, path.array(1).copy())


def tangent(xyz, closed):
    edges = np.roll(xyz, -1, axis=0) - xyz
    if not closed:
        edges[-1] = edges[-2]
    edges = unit(edges)
    summed = edges + np.roll(edges, 1, axis=0)
    valid = np.linalg.norm(summed, axis=1) > 1e-12
    if not closed:
        valid[[0, -1]] = False
    edges[valid] = unit(summed[valid])
    return edges


def roll(normals, axes, angles):
    return normals * np.cos(angles[:, None]) + np.cross(axes, normals) * np.sin(angles[:, None])


def samples(trace, poses, world, item):
    inverse = np.linalg.inv(world)
    xyz = poses[:, :3, 3] @ inverse[:3, :3].T + inverse[:3, 3]
    directions = tangent(xyz, item.path_closed)
    normals = oriented(trace, poses, inverse, directions)
    radius = interpolate(item, trace.parameters, "radius")
    tilt = interpolate(item, trace.parameters, "tilt")
    return np.column_stack((xyz, directions, roll(normals, directions, tilt), radius, tilt))


def interpolate(item, params, field, smooth=False):
    values = np.array([getattr(p, field) for p in item.points])
    left = params.astype(np.intp)
    t = params - left
    if smooth:
        t = t * t * (3 - 2 * t)
    return values[left] * (1 - t) + values[(left + 1) % len(values)] * t


def publish(mesh, trace, item, frame, cancel):
    if trace.domain != domain(mesh):
        raise ValueError("Guide indexed domain changed within the capture generation.")
    world = np.asarray(frame).reshape(4, 4)
    poses = surface_poses.resolve(mesh.array(0), trace.records, cancel)
    rows = samples(trace, poses, world, item)
    material = rows[:, :3].copy()
    offset = interpolate(item, trace.parameters, "clearance", smooth=True)
    direction = clearance_normals(mesh, item, trace, poses)
    rows[:, :3] += (direction * offset[:, None]) @ np.linalg.inv(world[:3, :3]).T
    return paths.restore(mesh.engine, rows, trace.parameters, item.path_closed), material


def clearance_normals(mesh, item, trace, poses):
    shared = [i for i, point in enumerate(item.points) if point.junction and point.clearance]
    normals = poses[:, :3, 2].copy()
    if not shared:
        return normals
    faces, xyz = mesh.array(3), mesh.array(0)
    corners = xyz[faces]
    area = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    summed = np.zeros_like(xyz)
    for vertices in faces.T:
        np.add.at(summed, vertices, area)
    selected = np.isin(trace.parameters, shared)
    rows = trace.records[selected]
    normals[selected] = unit(np.einsum("ij,ijk->ik", rows[:, 3:6], summed[rows[:, :3].astype(int)]))
    return normals


def oriented(trace, poses, inverse, directions):
    rotation = poses[:, :3, :3]
    normal = np.einsum("nij,nj->ni", rotation, trace.normal) @ inverse[:3, :3].T
    before = unit(np.einsum("nij,nj->ni", rotation, trace.tangent) @ inverse[:3, :3].T)
    normal = unit(normal - before * (normal * before).sum(axis=1, keepdims=True))
    axis = np.cross(before, directions)
    cosine = (before * directions).sum(axis=1)
    valid = cosine > -1 + 1e-12
    first = np.cross(axis[valid], normal[valid])
    normal[valid] += first + np.cross(axis[valid], first) / (1 + cosine[valid, None])
    return unit(normal - directions * (normal * directions).sum(axis=1, keepdims=True))
