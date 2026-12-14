"""Unite overlapping station bands in the barycentric plane of each guide face."""

import manifold3d as mf
import numpy as np

# Scale the unit triangle above the polygon clipper's rounding grid before union.
SCALE = 2**16


def candidates(parents, bands):
    order = np.argsort(parents, kind="stable")
    starts = np.r_[0, np.flatnonzero(np.diff(parents[order])) + 1]
    values = bands[order]
    span = np.maximum.reduceat(values, starts) - np.minimum.reduceat(values, starts)
    stops = np.r_[starts[1:], len(order)]
    # Adjacent bands occupy opposite half-spaces of their common station.
    for i in np.flatnonzero(span > 1):
        yield order[starts[i]:stops[i]]


def interior_cuts(start, stop, nodes, side):
    axis = (side + 1) % 3
    span = stop[axis] - start[axis]
    if abs(span) <= 1e-11:
        return ()
    edge = nodes[np.abs(nodes[:, side]) < 1e-11]
    fractions = (edge[:, axis] - start[axis]) / span
    inside = np.flatnonzero((fractions > 1e-10) & (fractions < 1 - 1e-10))
    return edge[inside[np.argsort(fractions[inside])], 1:]


def subdivide(ring, nodes):
    # A neighboring face still has the original cuts along the common guide edge.
    bary = np.column_stack([1 - ring.sum(1), ring])
    result = []
    for a, b in zip(bary, np.roll(bary, -1, axis=0), strict=True):
        result.append(a[1:])
        shared = (np.abs(a) < 1e-11) & (np.abs(b) < 1e-11)
        for side in np.flatnonzero(shared):
            result.extend(interior_cuts(a, b, nodes, side))
    return np.asarray(result)


def triangulate(region, weights):
    nodes = np.unique(weights.reshape(-1, 3).round(12), axis=0)
    rings = [subdivide(p / SCALE, nodes) for p in region.to_polygons()]
    faces = mf.triangulate(rings, epsilon=1e-11, allow_convex=False)
    points = np.concatenate(rings)
    bary = np.column_stack([1 - points.sum(1), points])
    triangles = bary[faces]
    areas = np.linalg.det(triangles) / 2
    keep = areas > 5e-14
    if not keep.any() or abs(areas[keep].sum() - region.area() / SCALE**2) > 1e-10:
        raise ValueError("Cannot preserve coverage. Widen the turn or reduce brush width.")
    return triangles[keep]


def combine(weights):
    uv = weights[:, :, 1:]
    region = mf.CrossSection(uv.round(12) * SCALE)
    area = np.linalg.det(weights).sum() / 2
    if area - region.area() / SCALE**2 <= 1e-11:
        return None
    return triangulate(region, weights)


def disjoint(parents, weights, bands, event):
    keep = np.ones(len(parents), dtype=bool)
    faces, fragments = [], []
    for rows in candidates(parents, bands):
        if event.is_set():
            raise ValueError("Cancelled guide clipping.")
        merged = combine(weights[rows])
        if merged is not None:
            keep[rows] = False
            faces.append(np.full(len(merged), parents[rows[0]], dtype=parents.dtype))
            fragments.append(merged)
    if not faces:
        return parents, weights
    return np.concatenate([parents[keep], *faces]), np.concatenate([weights[keep], *fragments])
