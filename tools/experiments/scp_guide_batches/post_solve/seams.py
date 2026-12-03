"""Match ordered boundary loops and weld a solved source to a tracked destination."""

import numpy as np
from scipy.spatial.distance import cdist


class Declined(ValueError):
    """This candidate cannot be published."""


def boundary_links(faces):
    if not len(faces):
        raise Declined("empty cut")
    edges = np.vstack((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]))
    _, index, counts = np.unique(
        np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    rim = edges[counts[index.ravel()] == 1]
    links = dict(rim.tolist())
    if not len(rim) or len(links) != len(rim) or set(links) != set(links.values()):
        raise Declined("open or branching boundary")
    return links


def cycles(faces):
    links = boundary_links(faces)
    rings = []
    while links:
        start = vertex = next(iter(links))
        loop = []
        while vertex in links:
            loop.append(vertex)
            vertex = links.pop(vertex)
        if vertex != start:
            raise Declined("open boundary chain")
        rings.append(np.asarray(loop))
    return rings


def costs(distance, shifts, record):
    n, m = distance.shape
    cells = (np.arange(m)[None, :] + shifts[:, None]) % m
    loss = np.full(cells.shape, np.inf)
    loss[:, 0] = distance[0, cells[:, 0]]
    decisions = []
    for i in range(1, n):
        moved = np.pad(loss[:, :-1], ((0, 0), (1, 0)), constant_values=np.inf)
        if record:
            decisions.append((moved <= loss)[0])
        loss = np.minimum(loss, moved) + distance[i, cells]
    return loss[:, -1], decisions


def align(long, short):
    distance = cdist(long, short, "sqeuclidean")
    size = len(short)
    shifts = np.arange(size)
    if len(long) == size:
        totals = distance[np.arange(size), (np.arange(size) + shifts[:, None]) % size].sum(axis=1)
        return (np.arange(size) + np.argmin(totals)) % size
    totals, _ = costs(distance, shifts, False)
    shift = int(np.argmin(totals))
    _, decisions = costs(distance, np.array([shift]), True)
    indices = [size - 1]
    for step in reversed(decisions):
        indices.append(indices[-1] - int(step[indices[-1]]))
    return (np.asarray(indices[::-1]) + shift) % size


def expansion(a, b, groups):
    rotated = np.flatnonzero((groups == 0) & (np.roll(groups, 1) != 0))[0]
    b, groups = np.roll(b, -rotated), np.roll(groups, -rotated)
    parts = [b[groups == i] for i in range(len(a))]
    anchors = np.array([part[0] for part in parts])
    inserts = {
        (int(a[i]), int(a[(i + 1) % len(a)])): part[1:]
        for i, part in enumerate(parts)
        if len(part) > 1
    }
    return anchors, inserts


def ring_fit(v, reflected, a, b):
    if len(a) >= len(b):
        anchors, inserts = b[align(reflected[a], v[b])], {}
    else:
        anchors, inserts = expansion(a, b, align(v[b], reflected[a]))
    return a, b, anchors, inserts


def boundary_pairs(v, donor, removed, record):
    from scipy.optimize import linear_sum_assignment

    source, target = cycles(donor), cycles(removed)
    record["source_loops"] = list(map(len, source))
    record["target_loops"] = list(map(len, target))
    if len(source) != len(target):
        raise Declined("different numbers of boundary loops")
    if len(source) > 1 and record.get("strategy") != "multi":
        raise Declined("multiple boundary loops")
    first = np.asarray([v[s].mean(axis=0) for s in source]) * [1, -1, 1]
    second = np.asarray([v[t].mean(axis=0) for t in target])
    left, right = linear_sum_assignment(cdist(first, second))
    return [(source[i], target[j]) for i, j in zip(left, right, strict=True)]


def fitted_rims(v, reflected, donor, removed, record):
    rows = [ring_fit(v, reflected, a, b) for a, b in boundary_pairs(v, donor, removed, record)]
    a, b, anchors, parts = zip(*rows, strict=True)
    return (
        np.concatenate(a),
        np.concatenate(b),
        np.concatenate(anchors),
        {k: p for m in parts for k, p in m.items()},
    )


def edge_position(rows, u, v):
    hits = [
        (j, k)
        for j, (ids, _) in enumerate(rows)
        for k in range(3)
        if ids[k] == u and ids[(k + 1) % 3] == v
    ]
    if len(hits) != 1:
        raise Declined("split edge not on one donor triangle")
    return hits[0]


def subdivide(rows, u, v, chain, fractions):
    j, k = edge_position(rows, u, v)
    ids, uv = rows.pop(j)
    x, y, z = np.roll(uv, -k, axis=0)
    verts = [u, *chain, v]
    positions = [x, *(x + t * (y - x) for t in fractions), y]
    for i in range(len(verts) - 1):
        rows.append(
            ([verts[i], verts[i + 1], ids[(k + 2) % 3]], [positions[i], positions[i + 1], z])
        )


def split_faces(v, donor, mapping, inserts):
    additions = {}
    for (a, b), chain in inserts.items():
        ids = np.flatnonzero(np.any((donor == a) & (np.roll(donor, -1, axis=1) == b), axis=1))
        if len(ids) != 1:
            raise Declined("ambiguous donor edge")
        j = int(ids[0])
        rows = additions.setdefault(j, [(mapping[donor[j]].tolist(), np.eye(3))])
        arc = v[np.r_[mapping[a], chain, mapping[b]]]
        lengths = np.linalg.norm(np.diff(arc, axis=0), axis=1).cumsum()
        subdivide(rows, mapping[a], mapping[b], chain, lengths[:-1] / lengths[-1])
    return additions


def new_faces(v, donor, mapping, inserts):
    base = mapping[donor]
    changes = split_faces(v, donor, mapping, inserts)
    valid = np.all(base != np.roll(base, 1, axis=1), axis=1)
    valid[list(changes)] = False
    original = np.flatnonzero(valid)
    extra = [(j, ids, uv) for j, rows in changes.items() for ids, uv in rows]
    tris = np.vstack([base[valid], *(ids for _, ids, _ in extra)])
    faces = np.r_[original, np.array([j for j, _, _ in extra], dtype=int)]
    return tris, faces, [(len(original) + i, np.asarray(uv)) for i, (_, _, uv) in enumerate(extra)]


def quality(v, f):
    edges = np.roll(v[f], -1, axis=1) - v[f]
    lengths = np.linalg.norm(edges, axis=2, keepdims=True)
    ed = edges / np.maximum(lengths, 1e-20)
    angles = np.rad2deg(np.arccos(np.clip(-np.sum(ed * np.roll(ed, 1, axis=1), axis=2), -1, 1)))
    smallest = angles.min(axis=1)
    return dict(
        min=float(smallest.min()),
        p05=float(np.quantile(smallest, 0.05)),
        under_one=int(sum(smallest < 1)),
    )
