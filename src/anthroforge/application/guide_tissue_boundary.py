"""Represent a zero-thickness welded tissue rim as one material boundary for collision."""

from typing import Any

import numpy as np


def edge_uses(faces):
    edges = np.column_stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel()))
    _, first, count = np.unique(
        np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True
    )
    return edges[first], count


def walls(rim, offset):
    a, b = rim.T
    return np.vstack((
        np.column_stack((b, a, a + offset)),
        np.column_stack((b, a + offset, b + offset)),
    ))


def paired_panels(base, faces):
    """Recover the matching front and reversed back of a rim-welded material sheet."""
    if len(faces) % 2:
        raise ValueError("Nonmanifold tissue has no paired material faces.")
    front, back = np.split(faces, 2)
    upper, first, indices = np.unique(front.ravel(), return_index=True, return_inverse=True)
    lower = back[:, ::-1].ravel()[first]
    triangles = indices.reshape(front.shape)
    if len(np.unique(lower)) != len(upper) or not np.array_equal(lower[triangles], back[:, ::-1]):
        raise ValueError("Nonmanifold tissue has inconsistent material connectivity.")
    if not np.array_equal(base[upper], base[lower]):
        raise ValueError("Nonmanifold tissue has mismatched material samples.")
    return upper, lower, triangles


def welded_rim(upper, lower, triangles):
    edges, counts = edge_uses(triangles)
    rim = edges[counts == 1]
    shared = np.intersect1d(upper, lower)
    if not len(rim) or np.any(counts > 2) or not np.array_equal(upper[rim], lower[rim]):
        raise ValueError("Expected two material sheets welded at the tissue rim.")
    if not np.array_equal(shared, np.unique(upper[rim])):
        raise ValueError("Tissue sheets also share vertices inside the rim.")
    return rim


def physical(mesh: Any, base: Any) -> tuple[Any, Any]:
    xyz, faces = mesh.array(0), mesh.array(3)
    pairs = coincident_rim_edges(xyz, base, faces)
    if not len(pairs):
        return mesh, base
    ids = np.arange(len(xyz))
    roots = rim_roots(pairs, ids)
    unique, inverse = np.unique(roots, return_inverse=True)
    tris = inverse[faces]
    distinct = (tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0])
    tris = tris[distinct]
    if not len(tris):
        raise ValueError("Tissue inflation collapsed its entire physical surface.")
    surface = mesh.engine.create_mesh(xyz[unique], tris.ravel(), np.arange(0, tris.size + 1, 3))
    return surface, base[unique]


def coincident_rim_edges(xyz: Any, base: Any, faces: Any) -> Any:
    start, end = faces.flatten(), np.roll(faces, -1, axis=1).flatten()
    zero = np.all(xyz[start] == xyz[end], axis=1) & np.all(base[start] == base[end], axis=1)
    return np.unique(np.sort(np.column_stack((start[zero], end[zero])), axis=1), axis=0)


def rim_roots(pairs: Any, ids: Any) -> Any:
    roots = ids.copy()
    for a, b in pairs:
        while a != roots[a]:
            a = roots[a]
        while b != roots[b]:
            b = roots[b]
        roots[max(a, b)] = min(a, b)
    while np.any(roots != roots[roots]):
        roots = roots[roots]
    return roots
