"""Local face queries. Keep parent vertex and triangle indices in the original guide."""
from weakref import WeakKeyDictionary

import numpy as np

from ..guide_projection import project as nearest
from .geometry import length

_bounds = WeakKeyDictionary()


def bounds(mesh):
    if mesh not in _bounds:
        vertices = mesh.array(0)[mesh.array(3)]
        _bounds[mesh] = vertices.min(1).T.copy(), vertices.max(1).T.copy()
    return _bounds[mesh]


def nearby(mesh, points, margin):
    low, high = bounds(mesh)
    first, last = points.min(0) - margin, points.max(0) + margin
    keep = (low[0] <= last[0]) & (high[0] >= first[0])
    for i in (1, 2):
        keep &= (low[i] <= last[i]) & (high[i] >= first[i])
    return np.flatnonzero(keep)


def subset(mesh, ids):
    original, faces = np.unique(mesh.array(3)[ids].ravel(), return_inverse=True)
    offsets = np.arange(0, len(faces) + 1, 3)
    return mesh.engine.create_mesh(mesh.array(0)[original], faces, offsets), original


def project(mesh, points, cancel=0):
    if mesh.counts[3] < 2048:
        return nearest(mesh, points, cancel)
    xyz = points.reshape(-1, 3)
    margin = max(0.001, np.ptp(xyz, axis=0).max() / 25)
    ids = nearby(mesh, xyz, margin)
    if len(ids):
        local, original = subset(mesh, ids)
        hits, normals, corners = nearest(local, points, cancel)
        if np.all(length(hits - points) < margin):
            return hits, normals, original[corners]
    return nearest(mesh, points, cancel)
