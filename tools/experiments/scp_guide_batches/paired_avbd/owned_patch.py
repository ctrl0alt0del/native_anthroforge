"""Preserve previously accepted root-owned reflected patches outside other SCPs' influence."""

import numpy as np
from scipy.spatial import cKDTree


def root_owned(seed, parent, faces):
    ancestry = np.fromfile(seed / "old-faces.bin", "<i4")
    mask = np.load(parent / "guide-contributors.npy")
    solely_root = (mask[:, 0] == 1) & np.all(mask[:, 1:] == 0, axis=1)
    keep = (ancestry >= 0) & solely_root[ancestry.clip(0)]
    allowed = np.ones(int(faces.max()) + 1, dtype=bool)
    allowed[faces[~keep].ravel()] = False
    return allowed


def triangle_spheres(geometry):
    points, faces = geometry
    vertices = points[faces]
    centers = vertices.mean(axis=1)
    radii = np.linalg.norm(vertices - centers[:, None, :], axis=2).max(axis=1)
    return cKDTree(centers), radii


def outside(points, geometry, padding):
    centers, radii = triangle_spheres(geometry)
    lists = centers.query_ball_point(points, float(radii.max()) + padding)
    clear = np.ones(len(points), dtype=bool)
    for i, ids in enumerate(lists):
        if ids:
            distances = np.linalg.norm(centers.data[ids] - points[i], axis=1)
            clear[i] = np.all(distances > radii[ids] + padding)
    return clear


def owned_pairs(vertices, faces, seed, parent, partner, other_sources, padding):
    allowed = root_owned(seed, parent, faces) & (partner >= 0)
    ids = np.flatnonzero(allowed)
    for geometry in other_sources:
        if not len(ids):
            break
        safe = outside(vertices[ids], geometry, padding)
        allowed[ids[~safe]] = False
        ids = ids[safe]
    return np.where(allowed & allowed[partner.clip(0)], partner, -1)
