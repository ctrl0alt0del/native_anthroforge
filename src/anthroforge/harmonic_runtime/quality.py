import numpy as np

from .correction import separate
from .patch import fair, patch_vertices


def stretched(x, d):
    f = d["f"]
    adjacent = np.roll(f, 1, axis=1)
    before = np.linalg.norm(d["x"][f] - d["x"][adjacent], axis=2)
    after = np.linalg.norm(x[f] - x[adjacent], axis=2)
    ratio = after / before
    flagged = ratio > 4.0
    return np.unique(np.r_[f[flagged], adjacent[flagged]])


def redistribute(x, d, c, adj, lap):
    ids = stretched(x, d)
    if not len(ids):
        return x
    mask = patch_vertices(adj, ids, 2)
    return separate(d, c, adj, lap, fair(x, mask, lap, d["x"]))
