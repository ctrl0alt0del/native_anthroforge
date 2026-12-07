import numpy as np
from igl.predicates import find_self_intersections
from scipy import sparse as sp
from scipy.sparse.linalg import spsolve


def adjacency(x, f):
    a = f.ravel()
    b = np.roll(f, -1, axis=1).ravel()
    adj = sp.coo_matrix((np.ones(len(a)), (a, b)), shape=(len(x), len(x))).tocsr()
    adj = adj.maximum(adj.T)
    adj.data[:] = 1.0
    return adj


def patch_vertices(adj, ids, rings):
    mask = np.zeros(adj.shape[0], dtype=bool)
    mask[ids] = True
    for _ in range(rings):
        mask |= (adj @ mask) > 0
    return mask


def fair(x, mask, lap, reference, fidelity=0.0):
    delta = x - reference
    lhs = lap[mask][:, mask].tocsc()
    rhs = -(lap[mask][:, ~mask] @ delta[~mask])
    if fidelity:
        lhs = lhs + fidelity * sp.eye(lhs.shape[0], format="csc")
        rhs += fidelity * delta[mask]
    out = x.copy()
    out[mask] = reference[mask] + spsolve(lhs, rhs)
    return out


def pairs(x, f):
    return find_self_intersections(x, f.astype(np.int64))[1]
