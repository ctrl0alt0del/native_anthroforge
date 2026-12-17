"""Extend directional constraints through connected triangle edges on the sheet."""

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from anthroforge.core.membranes import DirectMembrane
from anthroforge.native import construction, topology, triangle_material

from . import guide_contributions, guide_landmarks, membrane_directions


def require_arrows(source):
    if not isinstance(source, DirectMembrane) or not source.arrows:
        raise ValueError("Draw Membrane directions before using this operation.")
    if any(a.broken for a in source.arrows):
        raise ValueError("Provide valid Membrane directions before using this operation.")


def require_strip(source):
    require_arrows(source)
    arrow = source.arrows[0]
    branched = len(set(arrow.parents)) != len(arrow.parents)
    if len(source.loops) != 1 or len(source.arrows) != 1 or branched:
        raise ValueError("Superellipse needs one unbranched direction and a sheet without holes.")


def graph(mesh, edges):
    xyz = mesh.array(0)
    a, b = edges
    lengths = np.linalg.norm(xyz[a]-xyz[b], axis=1)
    links = csr_matrix((lengths, (a, b)), shape=(len(xyz), len(xyz)))
    return links + links.T


def sheet(doc, resources, source, base, cancel):
    _, guide = guide_landmarks.mesh(doc, resources, source.support_layer)
    origins, weights = triangle_material.arrays(base)
    if not len(origins) or origins[0] != guide.counts[3]:
        raise ValueError("Missing guide correspondence for the Membrane.")
    points = guide_contributions.contacts(base, guide, origins[1:], weights)
    mesh = topology.finalize(construction.deformed(base, points, cancel), None, cancel)
    return guide, mesh


def samples(guide, source, cancel):
    for arrow in source.arrows:
        if arrow.broken:
            raise ValueError("Repair interrupted Membrane directions before using them.")
        yield from membrane_directions.paths(guide, arrow, cancel)


def dense(points, values, step):
    length = np.r_[0., np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()]
    t = np.linspace(0., length[-1], max(2, int(np.ceil(length[-1]/step))+1))
    xyz = np.column_stack([np.interp(t, length, col) for col in points.T])
    return xyz, np.interp(t, length, values)


def seeds(mesh, paths, step, cancel):
    xyz, values = zip(*(dense(p, v, step) for p, v in paths), strict=True)
    points = np.vstack(xyz)
    resolved, corners, weights = membrane_directions.projected(mesh, points, cancel)
    if np.linalg.norm(resolved-points, axis=1).max() > 1e-6:
        raise ValueError("Direction leaves the current Membrane. Repair it before inflation.")
    ids = corners[np.arange(len(points)), weights.argmax(axis=1)]
    return ids, np.concatenate(values)


def longitudinal(links, mesh, paths, cancel):
    ids, heights = seeds(mesh, paths, np.median(links.data)/2, cancel)
    nodes, inverse, counts = np.unique(ids, return_inverse=True, return_counts=True)
    values = np.zeros(links.shape[0])
    values[nodes] = np.bincount(inverse, weights=heights)/counts
    distance, _, origins = dijkstra(links, indices=nodes, min_only=True, return_predecessors=True)
    if not np.isfinite(distance).all():
        raise ValueError("A disconnected region has no direction.")
    result = values[origins]
    weights, totals = averaging_weights(links)
    for _ in range(4):
        result = (weights @ result) / totals
        result[nodes] = values[nodes]
    return result


def averaging_weights(links):
    weights = links.copy()
    weights.data = 1/np.maximum(weights.data, 1e-12)
    return weights, np.asarray(weights.sum(axis=1)).ravel()


def smooth(prepared, values, settings):
    if settings.mode == "OFF" or not settings.strength or not settings.radius:
        return values
    links = prepared.links
    weights, totals = averaging_weights(links)
    changed = values
    count = min(64, max(1, int(settings.radius / np.median(links.data))))
    for _ in range(count):
        prepared.check_cancelled()
        changed = (weights @ changed) / totals
    limit = settings.maximum_change
    return values + np.clip(settings.strength*(changed-values), -limit, limit)
