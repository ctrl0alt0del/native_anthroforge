"""Studio-only clearance trial for mixed support. All field calculations use mm."""
from functools import partial

import igl
import numpy as np
from chart import norm
from igl.copyleft import cgal
from rim_guide import before_clearance, contribution
from scipy.spatial import cKDTree

from anthroforge.native import construction

# Tuned on the six-checkpoint human study. Never run during live customization.
RADIUS = 90.
PITCH = 3.
MAX_PASSES = 6


def contacts(points, xyz, faces):
    d, _, near, normals = igl.signed_distance(points, xyz, faces,
                                             igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)
    ids = np.flatnonzero(d > -.2)
    order = ids[np.argsort(-d[ids])]
    cells = np.round(near[order]/PITCH)
    chosen = order[np.unique(cells, axis=0, return_index=True)[1]]
    delta = points[chosen]-near[chosen]
    length = norm(delta)
    direction = normals[chosen].copy()
    active = length > 1e-9
    direction[active] = delta[active]/length[active, None]*np.sign(d[chosen[active], None])
    return near[chosen], direction, d[chosen]+.55


def spread(xyz, centers, direction, depth):
    tree = cKDTree(xyz)
    peak, total = np.zeros(len(xyz)), np.zeros_like(xyz)
    for start in range(0, len(centers), 128):
        part = cKDTree(centers[start:start+128])
        pairs = tree.sparse_distance_matrix(part, RADIUS, output_type='coo_matrix')
        ids = start+pairs.col
        weights = (1-(pairs.data/RADIUS)**2)**6 * depth[ids]
        np.maximum.at(peak, pairs.row, weights)
        np.add.at(total, pairs.row, direction[ids]*weights[:, None]**3)
    axis = total/np.maximum(1e-3, norm(total))[:, None]
    return .9*peak[:, None]*axis


def expand(guide, surface):
    v, f = surface
    points = np.vstack((v, v[f].mean(1), v[igl.edges(f)].mean(1)))
    xyz, faces = guide
    for _ in range(MAX_PASSES):
        centers, direction, depth = contacts(points, xyz, faces)
        if not len(centers):
            break
        xyz = xyz+spread(xyz, centers, direction, depth)
    return xyz


def repair(guide, xyz):
    # Give each connected group of folded faces a common local translation.
    origin, faces = guide
    pairs = cgal.remesh_self_intersections(xyz, faces, detect_only=True)[2]
    if not len(pairs):
        return xyz, False
    motion = xyz-origin
    for ids in clusters(faces[pairs].reshape(-1, 3)):
        gap = cKDTree(origin[ids]).query(origin)[0]
        b = np.clip(1-gap/12., 0, 1)
        motion += (motion[ids].mean(0)-motion)*(b*b*(3-2*b))[:, None]
    return origin+motion, True


def clusters(faces):
    from scipy.sparse.csgraph import connected_components

    ids, inverse = np.unique(faces, return_inverse=True)
    matrix = igl.adjacency_matrix(inverse.reshape(-1, 3))
    count, labels = connected_components(matrix, directed=False)
    if count > 64:
        raise ValueError('Too many folds in the guide. Revise the fill or placement.')
    for i in range(count):
        yield ids[labels == i]


def measure(replay, state):
    row = contribution(replay.engine, state['fit'], state['top'], replay.ids, replay.key)
    initial = expand(state['guide'], state['surface'])
    xyz, repaired = repair(state['guide'], initial)
    inspect = partial(replay.audit, tissues=[row])
    before = before_clearance(replay.guide, initial/1000, inspect) if repaired else 'pass'
    result = construction.deformed(replay.guide, xyz/1000, 0)
    receipt = inspect(result)
    if repaired:
        receipt['fold_repair'] = True
    report = replay.report(initial/1000, result.array(0), receipt)
    return dict(before=before, **report), result.array(0).copy()*1000, initial
