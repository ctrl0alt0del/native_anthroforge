"""Restrict each correction to a surface neighbourhood visible from its chosen view."""

import igl
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from .placement import intersections


def distances(patch):
    i, j = igl.edges(patch.f).T
    lengths = np.linalg.norm(patch.v[i] - patch.v[j], axis=1)
    return csr_matrix((lengths, (i, j)), shape=(len(patch.v),) * 2)


def neighbourhood(guide, patch, tree, graph, mark):
    distance, seed = tree.query(mark.point)
    if distance > max(mark.radius, .004):
        raise ValueError("Place the correction closer to the mesh.")
    lengths = dijkstra(graph, indices=seed, limit=mark.radius, directed=False)
    ids = np.flatnonzero(np.isfinite(lengths))
    if mark.axis:
        rays = np.tile(mark.axis, (len(ids), 1))
        hits = intersections(guide.tree, guide, patch.v[ids], rays)
        ids = ids[[not any(t > .00003 for _, t, _, _ in row) for row in hits]]
    if seed not in ids:
        raise ValueError("That spot is hidden. Turn the view toward it and try again.")
    return ids, lengths[ids] / mark.radius


def project(mesh, points, axis, reach):
    tree = igl.AABB()
    tree.init(mesh.v, mesh.f)
    directions = np.tile(axis, (len(points), 1))
    hits = intersections(tree, mesh, points - directions * reach, directions)
    return np.array([any(t < 2 * reach for _, t, _, _ in row) for row in hits])


def apply(guide, patch, mesh, marks, scores, gaps, reach):
    pins = np.zeros(len(patch.v), np.int8)
    pins[np.unique(igl.boundary_facets(patch.f)[0])] = -1
    if not marks:
        return pins
    graph, tree = distances(patch), cKDTree(patch.v)
    for mark in marks:
        ids, ratio = neighbourhood(guide, patch, tree, graph, mark)
        if mark.kind == "project":
            hit = project(mesh, patch.v[ids], mark.axis, reach) | (gaps[ids] == 0)
            strength = np.clip((1 - ratio) * 2.5, 0, 1)
            scores[ids] += strength * (np.where(hit, 1., -1.5) - scores[ids])
        else:
            pin(pins, ids, mark.kind)
    return pins


def pin(pins, ids, kind):
    sign = -1 if kind == "remove" else 1
    if np.any(pins[ids] == -sign):
        raise ValueError("These corrections conflict. Undo a mark or move it.")
    pins[ids] = sign
