"""Whole-face edits on the active checkpoint. Stroke lengths and radii use mm."""
import igl
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

from . import directional
from .bridges import scalar
from .chart import norm


def neighbors(f):
    adjacent = igl.triangle_triangle_adjacency(f)[0]
    i, j = np.where(adjacent >= 0)
    edges = f[i[:, None], (j[:, None]+np.arange(2)) % 3]
    return i, adjacent[i, j], np.sort(edges, axis=1)


def brush(guide, points, radius):
    v, f = guide
    gap, hits, _ = igl.point_mesh_squared_distance(points, v, f)
    if gap.max() > .001**2:
        raise ValueError('Draw on the active guide surface.')
    i, j, edges = neighbors(f)
    centers = v[f].mean(1)
    mid = v[edges].mean(1)
    lengths = norm(centers[i]-mid)+norm(centers[j]-mid)
    graph = csr_matrix((lengths, (i, j)), shape=(len(f),)*2)
    distance = dijkstra(graph, indices=np.unique(hits), min_only=True, limit=radius)
    return np.flatnonzero(np.isfinite(distance))


def trace(f, occupied, ends):
    start, end = ends
    blocked = np.setdiff1d(np.unique(f[occupied]), [start, end])
    edges = igl.edges(f[np.setdiff1d(np.arange(len(f)), occupied)])
    edges = edges[~np.isin(edges, blocked).any(1)]
    return edges.T


def path_cost(v, a, b, points):
    # Bias the shortest path toward the drawn curve, irrespective of event rate.
    length = np.r_[0., np.cumsum(norm(np.diff(points, axis=0)))]
    t = np.linspace(0, length[-1], 96)
    line = np.column_stack([np.interp(t, length, c) for c in points.T])
    gap = cKDTree(line).query((v[a]+v[b])*.5)[0]
    return norm(v[a]-v[b])*(1+gap/max(1., length[-1]*.1))


def route(guide, chosen, ends, points):
    v, f = guide
    i, j = ends
    a, b = trace(f, chosen, ends)
    costs = path_cost(v, a, b, points)
    graph = csr_matrix((costs, (a, b)), shape=(len(v),)*2)
    _, prev = dijkstra(graph, directed=False, indices=i, return_predecessors=True)
    if prev[j] < 0:
        raise ValueError('No open path between these endpoints. Move the ends apart.')
    path = [j]
    while path[-1] != i:
        path.append(prev[path[-1]])
    if norm(np.diff(v[path], axis=0)).sum() > 3*norm(np.diff(points, axis=0)).sum():
        raise ValueError('The path would detour around the footprint. Draw across the opening.')
    return np.array(path)


def separated(f, path):
    i, j, edges = neighbors(f)
    cuts = np.sort(np.column_stack((path[:-1], path[1:])), axis=1)
    # Shared edges give the dual graph. Block only edges crossed by the cut.
    size = np.int64(f.max()+1)
    keep = ~np.isin(edges @ [size, 1], cuts @ [size, 1])
    graph = csr_matrix((np.ones(keep.sum()), (i[keep], j[keep])), shape=(len(f),)*2)
    count, labels = connected_components(graph, directed=False)
    if count != 2:
        raise ValueError('Stroke did not isolate a single notch. Choose two different sides.')
    return labels


def endpoints(guide, chosen, params):
    vertices, local = np.unique(guide[1][chosen], return_inverse=True)
    rim = igl.boundary_loop(local.reshape(-1, 3))
    ids = np.asarray(params['ends'])
    if ids.shape != (2,) or ids.dtype.kind not in 'iu' or not np.isin(ids, rim).all():
        raise ValueError('Snap both ends to footprint boundary vertices.')
    if ids[0] == ids[1]:
        raise ValueError('Choose two different boundary vertices.')
    if abs(np.diff(np.flatnonzero(np.isin(rim, ids)))[0]) in (1, len(rim)-1):
        raise ValueError('These vertices already share a boundary edge.')
    return vertices[ids]


def display(state):
    region = state['regions'][0]
    axis = state['outline'].get('axis')
    suspects = []
    if region and axis is not None:
        suspects = np.flatnonzero(~directional.aligned(*region, np.asarray(axis)))
    return dict(editable=True, rim=igl.boundary_loop(region[1]) if region else [],
                glancing=suspects)


def close(guide, chosen, params, points):
    v, f = guide
    ends = endpoints(guide, chosen, params)
    points = np.vstack((v[ends[0]], points[1:-1], v[ends[1]]))
    path = route(guide, chosen, ends, points)
    outside = np.setdiff1d(np.arange(len(f)), chosen)
    labels = separated(f[outside], path)
    area = igl.doublearea(v, f[outside])
    side = np.bincount(labels, weights=area).argmin()
    return outside[labels == side]


def changed_faces(guide, selected, p):
    points = np.asarray(p['points'], dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or not 1 <= len(points) <= 4096:
        raise ValueError('Choose a shorter stroke on the guide.')
    if not np.isfinite(points).all():
        raise ValueError('Invalid stroke coordinates.')
    if p['tool'] == 'close' and len(selected) and len(points) >= 2:
        return np.r_[selected, close(guide, selected, p, points)]
    if p['tool'] not in ('add', 'erase'):
        raise ValueError('Start with Add brush or drag between two boundary vertices.')
    faces = brush(guide, points, scalar(p['radius'], .5, 50))
    if p['tool'] == 'erase':
        return selected[~np.isin(selected, faces)]
    return np.r_[selected, np.setdiff1d(faces, selected)]
