"""Batched projection to material triangles. All distances are in scene units."""

import numpy as np

from anthroforge.native import segment_queries

from ..guide_projection import project as project

MAX_STEPS = 4096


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
    values = np.asarray(values)
    position = np.interp(targets, axis, np.arange(len(axis)))
    left = np.floor(position).astype(int)
    right = np.minimum(left + 1, len(axis) - 1)
    return values[left] + (position - left)[..., None] * (values[right] - values[left])


def checked_path(points, spacing):
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
        raise ValueError("Supply finite XYZ guide positions.")
    axis = stations(points)
    if axis[-1] < 1e-10:
        raise ValueError("Drag along the guide to define a direction.")
    steps = int(np.ceil(axis[-1] / spacing))
    if steps > MAX_STEPS:
        raise ValueError("Use a wider brush or paint this long stroke in shorter sections.")
    return points, axis, steps


def resample(points, spacing):
    points, axis, steps = checked_path(points, spacing)
    return interpolate(axis, points, np.linspace(0, axis[-1], max(3, steps + 1)))


def frame(points, normals):
    tangent = np.gradient(points, axis=0)
    undefined = length(tangent) < 1e-12
    tangent[undefined] = np.diff(points, axis=0, append=points[-1:])[undefined]
    lateral = unit(np.cross(normals, tangent))
    return unit(np.cross(lateral, normals)), lateral


def local(points, matrix):
    inverse = np.linalg.inv(np.asarray(matrix).reshape(4, 4))
    return points @ inverse[:3, :3].T + inverse[:3, 3]


def relevant(view, starts, ends):
    candidates = view.get("occluders", ())
    if not candidates:
        return
    bounds = np.array([mesh.bounds for mesh, _ in candidates])
    poses = np.array([m for _, m in candidates]).reshape(-1, 4, 4)
    extent = (bounds[:, 3:] - bounds[:, :3]) / 2
    center = bounds[:, :3] + extent
    world = (poses[:, :3, :3] @ center[..., None])[..., 0] + poses[:, :3, 3]
    reach = (abs(poses[:, :3, :3]) @ extent[..., None])[..., 0] + 1e-10
    box = np.vstack([starts, ends])
    overlaps = (world + reach >= box.min(0)) & (world - reach <= box.max(0))
    for i in np.flatnonzero(overlaps.all(1)):
        yield candidates[i]


def view_origins(mesh, ends, view):
    if view.get("perspective", True):
        return np.broadcast_to(np.asarray(view["eye"], dtype=float), ends.shape)
    depth = 2 * length(np.ptp(mesh.array(0), axis=0))
    return ends - unit(np.array(view["direction"])) * depth


def visible(mesh, points, view, cancel):
    if not view:
        return np.ones(points.shape[:-1], dtype=bool)
    ends = points.reshape(-1, 3)
    starts = view_origins(mesh, ends, view)
    target = ends + (starts - ends) * 1e-7
    hidden = segment_queries.obstructed(mesh, starts, target, None, cancel)
    for obstacle, matrix in relevant(view, starts, target):
        rays = local(starts, matrix), local(target, matrix)
        hidden |= segment_queries.obstructed(obstacle, *rays, None, cancel)
    return ~hidden.reshape(points.shape[:-1])
