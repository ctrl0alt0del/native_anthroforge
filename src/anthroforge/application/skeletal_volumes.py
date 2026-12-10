"""Prepare physical SCP volumes in world units while retaining authored surface bindings."""

from weakref import WeakKeyDictionary

import numpy as np

from anthroforge.core.solidify import SolidifySettings
from anthroforge.native.construction import solidify

_surface_ready = WeakKeyDictionary()


def has_surface(mesh):
    if mesh not in _surface_ready:
        scale = max(np.subtract(mesh.bounds[3:], mesh.bounds[:3]))
        _surface_ready[mesh] = bool(scale and any_surface(mesh.array(0), mesh.array(3), scale))
    return _surface_ready[mesh]


def any_surface(points, faces, scale):
    for start in range(0, len(faces), 128):
        a, b, c = points[faces[start:start + 128]].transpose(1, 0, 2)
        normals = np.cross((b - a) / scale, (c - a) / scale)
        if np.max(np.abs(normals), initial=0) > 16 * np.finfo(float).eps:
            return True
    return False


def open_boundary(faces, count):
    keys = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = faces[:, i], faces[:, j]
        keys.append(np.minimum(a, b) * count + np.maximum(a, b))
    _, uses = np.unique(np.concatenate(keys), return_counts=True)
    return (uses == 1).any()


def thicken_open(request, points, faces):
    points, faces = supported_faces(points, faces)
    offsets = np.arange(0, faces.size + 1, 3)
    sheet = request.engine.create_mesh(points, faces.ravel(), offsets)
    settings = SolidifySettings(thickness=request.minimum_thickness, offset=0.0)
    volume = solidify(sheet, settings, request.cancel)
    return volume.array(0).copy(), volume.array(3).copy(), 0


def supported_faces(points, faces):
    scale = np.ptp(points, axis=0).max()
    a, b, c = points[faces].transpose(1, 0, 2)
    normals = np.cross((b - a) / scale, (c - a) / scale)
    valid = np.max(np.abs(normals), axis=1) > 16 * np.finfo(float).eps
    if valid.all():
        return points, faces
    used, ids = np.unique(faces[valid], return_inverse=True)
    return points[used], ids.reshape(-1, 3)


def closed_points(points, faces, minimum):
    centered = points - points.mean(axis=0)
    _, directions = np.linalg.eigh(centered.T @ centered)
    axis = directions[:, 0]
    height = centered @ axis
    width = np.ptp(height)
    if width >= minimum:
        return points
    if width <= np.finfo(float).eps * np.ptp(centered, axis=0).max():
        return separate_sides(points, faces, axis, minimum)
    offset = (height - (height.min() + height.max()) / 2) * (minimum / width - 1)
    return points + offset[:, None] * axis


def separate_sides(points, faces, axis, minimum):
    a, b, c = points[faces].transpose(1, 0, 2)
    area = np.cross(b - a, c - a) @ axis
    sided = np.zeros(len(points))
    for corner in faces.T:
        np.add.at(sided, corner, area)
    return points + (np.sign(sided) * minimum / 2)[:, None] * axis


def source_volume(request, record):
    source, points, triangles, start = record
    if source.kind != "SCP":
        return record
    faces = triangles - start
    if open_boundary(faces, len(points)):
        return (source, *thicken_open(request, points, faces))
    return source, closed_points(points, faces, request.minimum_thickness), triangles, start
