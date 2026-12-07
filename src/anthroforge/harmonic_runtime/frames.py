"""Orthonormal frame at an addressed triangle on a smooth surface."""

import numpy as np

from .geometry import normal, normals


def surface_frame(points, faces, face_ids, weights):
    indices = faces[face_ids]
    a, b, c = points[indices].transpose(1, 0, 2)
    anchor = np.einsum("ij,ijk->ik", weights, points[indices])
    sampled = np.einsum("ij,ijk->ik", weights, normals(points, faces)[indices])
    n = normal(
        np.where((np.linalg.norm(sampled, axis=1) > 1e-8)[:, None], sampled, np.cross(b - a, c - a))
    )
    tangent = b - a - np.sum((b - a) * n, axis=1)[:, None] * n
    other = c - a - np.sum((c - a) * n, axis=1)[:, None] * n
    t = normal(np.where((np.linalg.norm(tangent, axis=1) > 1e-10)[:, None], tangent, other))
    axes = np.stack([t, np.cross(n, t), n], axis=1)
    if not np.allclose(np.linalg.det(axes), 1, atol=1e-6):
        raise ValueError("Harmonic attachment has a degenerate surface frame.")
    return anchor, axes
