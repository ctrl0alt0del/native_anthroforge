"""Represent a zero-thickness welded tissue rim as one material boundary for collision."""

from typing import Any

import numpy as np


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
