"""March the cut on guide edges and derive one normalized boundary per connected region."""

from collections import defaultdict
from dataclasses import dataclass

import igl
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from ..membrane_boundary import simplify
from . import cut, placement

LEVELS = {"Light": (.8, .32), "Balanced": (1.8, .55), "Strong": (3.5, .8)}


@dataclass(frozen=True)
class Region:
    rows: tuple
    interior: tuple
    protected: frozenset
    area: float
    warnings: tuple


def contours(patch, mask):
    faces = patch.f
    mixed = faces[mask[faces].any(1) & ~mask[faces].all(1)]
    a, b = mixed, np.roll(mixed, -1, axis=1)
    crossing = mask[a] != mask[b]
    pairs = np.sort(np.column_stack((a[crossing], b[crossing])), axis=1)
    edges, inverse = np.unique(pairs, axis=0, return_inverse=True)
    mids = patch.v[edges].mean(axis=1)
    anchors = np.where(mask[edges[:, 0]], edges[:, 0], edges[:, 1])
    for loop in walk(inverse.reshape(-1, 2)):
        yield anchors[loop[0]], mids[loop]


def walk(segments):
    links = defaultdict(list)
    for a, b in segments:
        links[a].append(b)
        links[b].append(a)
    if any(len(neighbors) != 2 for neighbors in links.values()):
        raise ValueError("An outline reaches an open edge. Move it inside the checkpoint.")
    while links:
        yield trace(links)


def trace(links):
    first = current = next(iter(links))
    loop = []
    while current in links:
        loop.append(current)
        a, b = links.pop(current)
        current = a if a in links else b
    if first not in (a, b):
        raise ValueError("Invalid outline. Adjust the footprint.")
    return loop


def resample(row, sigma):
    xyz = np.vstack((row, row[0]))
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(xyz, axis=0), axis=1))]
    count = max(12, int(arc[-1] / .0004))
    samples = np.linspace(0, arc[-1], count, endpoint=False)
    points = np.column_stack([np.interp(samples, arc, axis) for axis in xyz.T])
    return points, gaussian_filter1d(points, sigma * .001 * count / arc[-1], axis=0, mode="wrap")


def smooth(guide, row, draft):
    sigma, tolerance = LEVELS[draft.level]
    original, adjusted = resample(row, sigma)
    tips = [m.point for m in draft.marks if m.kind == "tip"]
    ids = []
    for point in tips:
        delta = np.linalg.norm(original - point, axis=1)
        if delta.min() < .01:
            ids.append(int(delta.argmin()))
            adjusted[ids[-1]] = point
    points = list(map(tuple, guide.closest(adjusted)[2]))
    protected = {points[i] for i in ids}
    chosen = simplify([*points, points[0]], protected, tolerance * .001)[:-1]
    return tuple(chosen if len(chosen) >= 3 else map(tuple, row)), protected


def region(guide, patch, ids, loops, draft, area):
    boundary = np.vstack(loops)
    distances = cKDTree(boundary).query(patch.v[ids])[0]
    interior = tuple(patch.v[ids[distances.argmax()]])
    rows, protected = [], set()
    for loop in sorted(loops, key=len, reverse=True):
        points, fixed = smooth(guide, loop, draft)
        rows.append(points)
        protected.update(fixed)
    warnings = []
    if len(rows) > 1:
        warnings.append(f"Check {len(rows) - 1} opening(s).")
    if area < 1 or distances.max() < .002:
        warnings.append("Small or narrow region. Check its shape.")
    return Region(tuple(rows), interior, frozenset(protected), area, tuple(warnings))


def split(guide, patch, mask, draft):
    graph = igl.adjacency_matrix(patch.f).tocsr()
    _, labels = connected_components(graph[mask][:, mask], directed=False)
    owner = np.full(len(mask), -1)
    owner[mask] = labels
    loops = defaultdict(list)
    for index, loop in contours(patch, mask):
        loops[owner[index]].append(loop)
    weights = igl.doublearea(patch.v, patch.f) * 1e4 / 6
    area = np.bincount(patch.f.ravel(), weights=np.repeat(weights, 3))
    for key, rows in loops.items():
        ids = np.flatnonzero(owner == key)
        yield region(guide, patch, ids, rows, draft, float(area[ids].sum()))


def solve(guide, draft, check=lambda: None):
    if draft.pose.docked is None:
        raise ValueError("Dock the mesh before finding its outline.")
    mesh = placement.fitted(draft.rig, draft.pose)
    patch, normals = cut.local(guide, mesh)
    check()
    gaps = cut.shadow(patch, normals, mesh)
    check()
    mask = cut.minimize(guide, patch, mesh, gaps, draft)
    check()
    regions = sorted(split(guide, patch, mask, draft), key=lambda r: -r.area)
    return checked(regions, draft)


def checked(regions, draft):
    if not regions:
        raise ValueError("The mesh does not define a bounded region.")
    if sum(len(r.protected) for r in regions) != sum(m.kind == "tip" for m in draft.marks):
        raise ValueError("A tip missed the outline or touches two rims. Move it nearer one edge.")
    return tuple(regions)
