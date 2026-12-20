"""Build sparse, same-index checkpoint updates for a frozen guide in the experiment."""
from dataclasses import dataclass

import igl
import numpy as np
from chart import norm
from depth import Source
from quality import crossings
from scipy.sparse import diags
from scipy.sparse.csgraph import laplacian
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

GAINS = (0., .5, 1., 1.5)


@dataclass(frozen=True)
class Update:
    changed: np.ndarray
    positions: np.ndarray
    active: np.ndarray
    rays: np.ndarray
    floor: np.ndarray
    start: np.ndarray
    thickness: np.ndarray
    lateral: float

    def apply(self, v, gain):
        if gain not in GAINS:
            raise ValueError("Only replay checked settings on the captured guide")
        lifted = np.maximum(self.floor, self.start + gain * self.thickness)
        out = v.copy()
        out[self.changed] = self.positions
        out[self.active] += self.rays * lifted[:, None]
        return out


def correspondence(a, v):
    distance, ids = cKDTree(v).query(a)
    native = distance < 1.e-7
    selected = ids[native]
    if not len(selected) or len(np.unique(selected)) != len(selected):
        raise ValueError("Missing or ambiguous guide correspondence")
    return native, selected


def spread(v, t, active, tangent):
    graph = igl.adjacency_matrix(t).astype(float).tocsr()
    edges = igl.edges(t)
    pitch = np.median(norm(v[edges[:, 0]] - v[edges[:, 1]]))
    width = max(5*pitch, 2*norm(tangent).max())
    dist = cKDTree(v[active]).query(v)[0]
    free = (dist > 0) & (dist < 3*width)
    lap = laplacian(graph).tocsr()
    system = lap[free][:, free] + diags(np.repeat(1.5*(pitch/width)**2, free.sum()))
    shift = np.zeros_like(v)
    shift[active] = tangent
    if free.any():
        shift[free] = spsolve(system.tocsc(), graph[free][:, active] @ tangent)
    return shift


def local_intersections(guide, moved, d):
    # Recompute the selected hits in double precision close to each candidate vertex.
    reach = norm(np.ptp(guide.p, axis=0)) + 1.
    rows = guide.tree.intersect_ray(guide.p, guide.g, moved-reach*d, d)
    if any(not row for row in rows):
        raise ValueError("Lost the guide along a displaced ray")
    ids = [min(row, key=lambda hit: abs(hit[1]-reach))[0] for row in rows]
    a, b, c = guide.p[guide.g[ids]].transpose(1, 0, 2)
    n = np.cross(b-a, c-a)
    denominator = np.sum(n*d, axis=1)
    if np.any(denominator <= 1.e-10):
        raise ValueError("Approached a hidden or edge-on surface")
    return np.sum(n*(a-moved), axis=1)/denominator


def surface_floor(guide, anchor, moved, d):
    delta = norm(moved-anchor)
    shifted = delta > 1.e-7
    low = np.zeros(len(moved))
    if shifted.any():
        low[shifted] = local_intersections(guide, moved[shifted], d[shifted])
    if np.any(abs(low) > 4*delta + 1.):
        raise ValueError("Possible jump to the other side of the guide")
    return low


def proposed(guide, active, mask, shift, fit, amount):
    v = guide.p
    changed = np.flatnonzero(norm(shift) * amount > 1.e-7)
    other = np.setdiff1d(changed, active)
    xyz = v.copy()
    xyz[changed] += amount * shift[changed]
    if len(other):
        xyz[other] = guide.tree.squared_distance(v, guide.g, xyz[other])[2]
    rays = fit.chart.rays(xyz[active])
    floor = surface_floor(guide, v[active], xyz[active], rays)
    return Update(changed, xyz[changed], active, rays, floor,
                  fit.spans.low[mask], fit.thickness[mask], amount)


def valid(guide, update, gain):
    v, f = guide.p, guide.g
    moved = update.apply(v, gain)
    if crossings(moved, f) or np.min(igl.doublearea(moved, f)) <= 1.e-10:
        return False
    dist = igl.signed_distance(moved[update.active], v, f, igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
    return np.min(dist) > -1.e-5


def bake(a, v, t, fit):
    mask, active = correspondence(a, v)
    shift = spread(v, t, active, fit.origin[mask] - a[mask])
    guide = Source(v, t)
    for scale in (1., .75, .5, .25, 0.):
        try:
            update = proposed(guide, active, mask, shift, fit, scale)
        except ValueError:
            continue
        if all(valid(guide, update, g) for g in GAINS):
            return update
    raise ValueError("No safe tested checkpoint replay")
