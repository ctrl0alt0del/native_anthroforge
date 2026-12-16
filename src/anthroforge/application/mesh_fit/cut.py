"""Binary minimum cut on the refined checkpoint. Both labels may have multiple components."""

import igl
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order, maximum_flow
from scipy.spatial import cKDTree

from .model import Surface
from .placement import unit

REACH = .09
LOCK = 100_000_000


def local(guide, mesh):
    lower, upper = mesh.v.min(0) - REACH, mesh.v.max(0) + REACH
    near = np.all((guide.v >= lower) & (guide.v <= upper), axis=1)
    ids, inverse = np.unique(guide.f[near[guide.f].any(1)], return_inverse=True)
    if not len(ids):
        raise ValueError("Move the mesh closer to the checkpoint.")
    faces = inverse.reshape(-1, 3)
    adjacency = igl.adjacency_matrix(faces).tocsr()
    normals = guide.normals[ids]
    for _ in range(2):
        normals = unit(normals + unit(adjacency @ normals))
    refined, faces = igl.upsample(np.column_stack((guide.v[ids], normals)), faces, 2)
    return Surface(refined[:, :3], faces), unit(refined[:, 3:])


def shadow(patch, normals, mesh):
    tree = igl.AABB()
    tree.init(mesh.v, mesh.f)
    extent = REACH * np.abs(normals)
    inside = (patch.v + extent >= mesh.v.min(0)) & (patch.v - extent <= mesh.v.max(0))
    ids = np.flatnonzero(inside.all(1))
    axes = normals[ids]
    rays = tree.intersect_ray(mesh.v, mesh.f, patch.v[ids] - axes * REACH, axes)
    gap = np.full(len(patch.v), np.inf)
    gap[ids] = [distance(row) for row in rays]
    return gap


def distance(row):
    hits = sorted({hit[1] - REACH for hit in row})
    if sum(d >= 0 for d in hits) % 2:
        return 0.
    return min((abs(d) for d in hits if abs(d) <= REACH), default=np.inf)


def support(draft):
    nodes = draft.pose.docked
    for i, line in enumerate(draft.rig.lines):
        if i in draft.disabled:
            continue
        for a, b in zip(line[:-1], line[1:], strict=True):
            count = max(2, int(np.linalg.norm(nodes[a] - nodes[b]) / .002))
            yield np.linspace(nodes[a], nodes[b], count)


def evidence(patch, gaps, draft):
    lines = list(support(draft))
    if not lines:
        raise ValueError("Keep at least one branch.")
    distance = cKDTree(np.vstack(lines)).query(patch.v)[0]
    # Penalise unrelated sheets visible through a fold or across the body.
    reach = np.clip(.012 + .45 * distance, .012, .045)
    reward = np.where(gaps < reach, 1 - .8 * gaps.clip(max=REACH) / reach, -1.)
    reward[distance < .003] += 1.25
    if draft.disabled:
        missing = [draft.pose.docked[list(draft.rig.lines[i])] for i in draft.disabled]
        reward[cKDTree(np.vstack(missing)).query(patch.v)[0] + .003 < distance] = -1.
    return reward


def constraints(patch, marks):
    pins = np.zeros(len(patch.v), np.int8)
    pins[np.unique(igl.boundary_facets(patch.f)[0])] = -1
    tree = cKDTree(patch.v)
    for mode, point, radius in marks:
        ids = tree.query_ball_point(point, radius)
        if not ids:
            raise ValueError("Place the correction closer to the mesh.")
        sign = -1 if mode == "remove" else 1
        if np.any(pins[ids] == -sign):
            raise ValueError("These corrections conflict. Undo a mark or move it.")
        pins[ids] = sign
    return pins


def capacities(patch, reward, pins, penalty):
    n = len(patch.v)
    a, b = patch.f, np.roll(patch.f, -1, axis=1)
    lengths = np.linalg.norm(patch.v[a] - patch.v[b], axis=2) * 1000
    factors = (lengths.sum(1, keepdims=True) - 2 * lengths) / 4
    areas = igl.doublearea(patch.v, patch.f) * 1e6 / 6
    data = reward * np.bincount(a.ravel(), weights=np.repeat(areas, 3))
    terminal = np.where(pins, pins * LOCK, np.rint(100 * data).clip(-LOCK / 2, LOCK / 2))
    pair = np.rint(factors.ravel() * penalty * 100).clip(0, LOCK // 2)
    ids = np.arange(n)
    start = np.r_[a.ravel(), b.ravel(), np.where(terminal > 0, n, ids)]
    end = np.r_[b.ravel(), a.ravel(), np.where(terminal > 0, ids, n + 1)]
    costs = np.r_[pair, pair, abs(terminal)].astype(np.int64)
    return coo_matrix((costs, (start, end)), shape=(n + 2, n + 2)).tocsr()


def minimize(patch, gaps, draft):
    pins = constraints(patch, draft.marks)
    graph = capacities(patch, evidence(patch, gaps, draft), pins, .9)
    graph.eliminate_zeros()
    n = len(patch.v)
    residual = graph - maximum_flow(graph, n, n + 1).flow
    residual.eliminate_zeros()
    mask = np.zeros(n + 2, bool)
    mask[breadth_first_order(residual, n, return_predecessors=False)] = True
    if not mask[:n].any() or not mask[:n][pins > 0].all() or mask[:n][pins < 0].any():
        raise ValueError("No usable region. Adjust placement or corrections.")
    return mask[:n]
