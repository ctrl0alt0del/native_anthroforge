"""Sample a bounded interval envelope and flag missing rays and separated layers."""
from dataclasses import dataclass

import igl
import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve

from .chart import norm


@dataclass(frozen=True)
class Spans:
    low: np.ndarray
    high: np.ndarray
    valid: np.ndarray
    count: np.ndarray
    gaps: np.ndarray


class Source:
    def __init__(self, p, g):
        if not np.isfinite(p).all() or not len(g) or g.min() < 0 or g.max() >= len(p):
            raise ValueError("Expected finite reference triangles")
        if g.shape[1:] != (3,) or igl.doublearea(p, g).max() <= 1.e-10:
            raise ValueError("Reference needs triangular faces of positive area")
        self.p = p
        self.g = g
        self.tree = igl.AABB()
        self.tree.init(p, g)

    def hits(self, a, d):
        reach = norm(np.ptp(np.vstack((a, self.p)), axis=0)) + 1.
        rows = self.tree.intersect_ray(self.p, self.g, a - reach * d, d)
        return [np.sort([r[1] - reach for r in row]) for row in rows]

    def distance(self, points):
        return np.sqrt(self.tree.squared_distance(self.p, self.g, points)[0])


def extend(f, h, good):
    graph = igl.adjacency_matrix(f).astype(float).tocsr()
    lap = diags(np.asarray(graph.sum(1)).ravel()) - graph
    result = h.copy()
    if not good.any():
        raise ValueError("No ray spans")
    if not good.all():
        source = graph[~good][:, good] @ h[good]
        result[~good] = spsolve(lap[~good][:, ~good].tocsc(), source)
    return result


def seed(source, a, f, d):
    hits = source.hits(a, d)
    counts = np.array([len(h) for h in hits])
    spans = np.array([[r[0], r[-1]] if len(r) else [0., 0.] for r in hits])
    good = (counts > 0) & (counts % 2 == 0) & (np.ptp(spans, axis=1) > 1.e-6)
    gaps = np.array([np.diff(s)[1::2].sum() for s in hits])
    middle = extend(f, spans.mean(1), good)
    edges = igl.edges(f)
    pitch = np.median(norm(a[edges[:, 0]] - a[edges[:, 1]]))
    spans[~good] = middle[~good, None] + pitch * np.array([-.025, .025])
    return Spans(*spans.T, good, counts, gaps)
