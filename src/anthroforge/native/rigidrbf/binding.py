"""Bind compact weights to corresponding driver meshes in physical units."""

from dataclasses import dataclass

import igl
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree


@dataclass(frozen=True)
class Mesh:
    points: np.ndarray
    faces: np.ndarray


def require(value, msg):
    if not value:
        raise ValueError(msg)


def freeze(mesh, units):
    x = np.ascontiguousarray(mesh.points, dtype=float) * units
    f = np.asarray(mesh.faces)
    require(x.ndim == 2 and x.shape[1] == 3 and np.isfinite(x).all(), "Invalid coordinates")
    indexed = f.ndim == 2 and f.shape[1] == 3 and f.size and f.dtype.kind in "iu"
    require(indexed, "Expected indexed triangles")
    require(f.min() >= 0 and f.max() < len(x), "Out-of-range triangle")
    f = f.astype(np.int64, copy=True, order="C")
    require(np.all(igl.doublearea(x, f) > 0), "Degenerate input")
    require(len(np.unique(f)) == len(x), "Mesh contains unused vertices")
    x.setflags(write=False)
    f.setflags(write=False)
    return Mesh(x, f)


def positions(neutral, current, units):
    x = np.asarray(current.points, dtype=float) * units
    require(x.shape == neutral.points.shape and np.isfinite(x).all(), "Invalid source positions")
    require(np.array_equal(neutral.faces, current.faces), "Source topology changed")
    return x


def distances(query, sources, h, cancel):
    m = np.full((len(query), len(sources)), np.inf)
    near = cKDTree(np.vstack([s.points for s in sources])).query(query)[0][:, None] + h
    for j, obj in enumerate(sources):
        cancel()
        v = obj.points
        use = ((query + near >= v.min(0)) & (query - near <= v.max(0))).all(1)
        if use.any():
            m[use, j] = np.sqrt(igl.point_mesh_squared_distance(query[use], v, obj.faces)[0])
    require(np.isfinite(m.min(1)).all(), "No source in range")
    return m


def blend_matrix(d, reach):
    r = np.clip((d - d.min(1, keepdims=True)) / reach, 0, 1)
    weights = (1 - r) ** 4 * (1 + 4 * r)
    return csr_matrix(weights / weights.sum(1, keepdims=True))


def lengths(x, f):
    g = igl.adjacency_matrix(f).astype(float).tocsr()
    i, j = g.nonzero()
    g.data[:] = np.linalg.norm(x[i] - x[j], axis=1)
    return g


def projections(x, f, sources):
    tree = igl.AABB()
    tri = np.ascontiguousarray(f, dtype=np.int64)
    tree.init(x, tri)
    samples = np.vstack(sources)
    _, hits, _ = tree.squared_distance(x, tri, samples)
    ids = np.repeat(np.arange(len(sources)), [len(p) for p in sources])
    seeds = np.zeros((len(x), len(sources)), dtype=bool)
    seeds[tri[hits].ravel(), ids.repeat(3)] = True
    return seeds


def relative_filter(graph, seeds, weights, h, nearest, cancel):
    b = weights.tocsc(copy=True)
    for j in range(b.shape[1]):
        cancel()
        sl = slice(*b.indptr[j : j + 2])
        rows = b.indices[sl]
        start = np.flatnonzero(seeds[:, j])
        if not len(rows):
            continue
        dist = dijkstra(graph, indices=start, limit=2 * h + nearest[rows].max(), min_only=True)
        r = np.clip((dist[rows] - nearest[rows]) / h - 1.0, 0.0, 1.0)
        b.data[sl] *= (1.0 - r) ** 2 * (1.0 + 2 * r)
    b.eliminate_zeros()
    return b


def bind(target, sources, radius, cancel):
    x, faces = target.points, target.faces
    weights = blend_matrix(distances(x, sources, radius, cancel), radius)
    graph = lengths(x, faces)
    seeds = projections(x, faces, [s.points for s in sources])
    nearest = dijkstra(graph, indices=np.flatnonzero(seeds.any(1)), min_only=True)
    require(np.isfinite(nearest).all(), "Component without a source projection")
    offset = np.maximum(nearest - radius, 0.0)
    result = relative_filter(graph, seeds, weights, radius, offset, cancel).tocsr()
    total = result.sum(axis=1).A1
    require(np.all(total > 0.0), "Full rebuild required. No eligible local driver.")
    result.data /= np.repeat(total, np.diff(result.indptr))
    return result
