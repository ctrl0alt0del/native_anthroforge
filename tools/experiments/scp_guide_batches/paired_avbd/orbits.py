"""Construct reduced blocks for the study's fixed Y-plane in project coordinates."""

from itertools import combinations

import numpy as np
from scipy.spatial import cKDTree

FLIP = np.array([1.0, -1.0, 1.0])


def mesh(path):
    v = np.fromfile(path / "latest.bin", "<f8").reshape(-1, 3)
    return v, np.fromfile(path / "faces.bin", "<i4").reshape(-1, 3)


def correspondence(v, tolerance):
    gap, other = cKDTree(v).query(v * FLIP)
    valid = (gap <= tolerance) & (other[other] == np.arange(len(v)))
    return np.where(valid, other, -1)


def triangles_facing(f):
    cyclic = (np.argmin(f, axis=1)[:, None] + np.arange(3)) % 3
    return np.take_along_axis(f, cyclic, axis=1)


def matching_faces(f, partner):
    actual = triangles_facing(f)
    reflected = triangles_facing(partner[f[:, ::-1]])
    kind = np.dtype((np.void, actual.dtype.itemsize * 3))
    keys = np.ascontiguousarray(actual).view(kind).ravel()
    other = np.ascontiguousarray(reflected).view(kind).ravel()
    return np.isin(other, keys)


def eligible(v, f, tolerance):
    partner = correspondence(v, tolerance)
    if np.all(partner < 0):
        return partner
    matches = matching_faces(f.astype(np.int64), partner)
    same = partner[f]
    crosses = np.any(
        (same[:, :, None] == f[:, None, :]) & (f[:, :, None] != f[:, None, :]), axis=(1, 2)
    )
    bad = np.zeros(len(v), dtype=bool)
    bad[f[~matches | crosses].ravel()] = True
    return np.where(bad | bad[partner.clip(0)], -1, partner)


def stencils(f):
    edges = {}
    for a, b, c in f.tolist():
        for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
            key = (min(i, j), max(i, j))
            if key in edges:
                yield (i, j, k, edges.pop(key))
            else:
                edges[key] = k
    if edges:
        raise ValueError("Expected a closed shell.")


def color_sets(f, representative):
    adjacency = {int(key): set() for key in np.unique(representative)}
    for stencil in stencils(f):
        members = set(representative[list(stencil)])
        for i, j in combinations(members, 2):
            adjacency[i].add(j)
            adjacency[j].add(i)
    return adjacency


def colors(f, representative):
    assigned, groups = {}, []
    for i, neighbors in color_sets(f, representative).items():
        used = {assigned[j] for j in neighbors if j in assigned}
        color = next(c for c in range(len(used) + 1) if c not in used)
        if color == len(groups):
            groups.append([])
        groups[color].append(i)
        assigned[i] = color
    return groups


def write_plan(path, v, f, partner, mode):
    paired = np.count_nonzero((partner >= 0) & (partner != np.arange(len(v)))) // 2
    if not paired or not mode:
        path.write_text("0\n")
        return 0
    index = np.arange(len(v))
    canonical = np.where((partner >= 0) & (v[:, 1] < 0), partner, index)
    groups = colors(f, canonical)
    with path.open("w") as out:
        print(mode, len(v), len(groups), file=out)
        for group in groups:
            print(len(group), file=out)
            np.savetxt(out, np.column_stack((group, partner[group])), fmt="%d")
    return int(paired)
