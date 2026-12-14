"""Batched projection to material triangles. All distances are in scene units."""

import numpy as np

from anthroforge.core.entities import IDENTITY
from anthroforge.native import point_attachments, segment_queries


def rows(values):
    return tuple(map(tuple, values.tolist()))


def length(vectors):
    return np.linalg.norm(vectors, axis=-1)


def unit(vectors):
    sizes = length(vectors)
    if np.any(sizes < 1e-12):
        raise ValueError("Direction is undefined here. Redraw the turn on a smooth guide face.")
    return vectors / sizes[..., None]


def stations(points):
    return np.r_[0.0, np.cumsum(length(np.diff(points, axis=0)))]


def interpolate(axis, values, targets):
    return np.stack([np.interp(targets, axis, column) for column in np.asarray(values).T], -1)


def resample(points, spacing):
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
        raise ValueError("Supply finite XYZ guide positions.")
    axis = stations(points)
    if axis[-1] < 1e-10:
        raise ValueError("Drag along the guide to define a direction.")
    steps = int(np.ceil(axis[-1] / spacing))
    if steps > 4096:
        raise ValueError("Use a wider brush or paint this long stroke in shorter sections.")
    samples = np.unique(np.r_[axis, np.linspace(0, axis[-1], max(3, steps + 1))])
    return interpolate(axis, points, samples[np.r_[True, np.diff(samples) > 1e-10]])


def project(mesh, points, cancel=0):
    shape = points.shape
    flat = np.ascontiguousarray(points.reshape(-1, 3))
    _, records = point_attachments.capture(mesh.engine, [mesh.handle], [IDENTITY], flat, cancel=cancel)
    corners = records[:, :3].astype(int)
    faces = mesh.array(0)[corners]
    positions = np.einsum("ij,ijk->ik", records[:, 3:6], faces)
    normals = unit(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]))
    return positions.reshape(shape), normals.reshape(shape), corners


def frame(points, normals):
    tangent = np.gradient(points, axis=0)
    undefined = length(tangent) < 1e-12
    tangent[undefined] = np.diff(points, axis=0, append=points[-1:])[undefined]
    lateral = unit(np.cross(normals, tangent))
    return unit(np.cross(lateral, normals)), lateral


def local(points, matrix):
    inverse = np.linalg.inv(np.asarray(matrix).reshape(4, 4))
    return points @ inverse[:3, :3].T + inverse[:3, 3]


def visible(mesh, points, view, cancel):
    if not view:
        return np.ones(points.shape[:-1], dtype=bool)
    ends = points.reshape(-1, 3)
    eye = np.asarray(view["eye"], dtype=float)
    starts = np.broadcast_to(eye, ends.shape).copy()
    if not view.get("perspective", True):
        starts = ends - unit(np.array(view["direction"])) * (2 * length(np.ptp(mesh.array(0), axis=0)))
    target = ends + (starts - ends) * 1e-7
    hidden = segment_queries.obstructed(mesh, starts, target, None, cancel)
    for obstacle, matrix in view.get("occluders", ()):
        hidden |= segment_queries.obstructed(obstacle, local(starts, matrix), local(target, matrix), None, cancel)
    return ~hidden.reshape(points.shape[:-1])
