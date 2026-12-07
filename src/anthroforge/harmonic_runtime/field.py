import igl
import numpy as np
from scipy import ndimage as nd
from scipy import sparse as sp
from scipy.sparse.linalg import splu

from .geometry import raw
from .rays import Skeleton

DIRS = np.vstack([np.eye(3, dtype=int), -np.eye(3, dtype=int)])


def winding(p, f, q):
    return igl.fast_winding_number(p, f.astype(np.int64), np.ascontiguousarray(q))


def lattice(x, f, h):
    origin = x.min(0) - 4 * h
    shape = np.ceil((x.max(0) + 4 * h - origin) / h).astype(int) + 1
    ijk = np.indices(shape, dtype=int).reshape(3, -1).T
    xyz = origin + ijk * h
    inside = np.zeros(len(xyz), bool)
    for block in np.array_split(np.arange(len(xyz)), max(1, len(xyz) // 160000)):
        inside[block] = winding(x, f, xyz[block]) > 0.5
    mask = nd.binary_dilation(inside.reshape(shape), iterations=3)
    return origin, mask, ijk[mask.ravel()], xyz[mask.ravel()]


def solid_labels(parts, xyz):
    label = np.full(len(xyz), -1, int)
    for i, (p, _, f) in enumerate(parts):
        near = np.all((xyz >= p.min(0)) & (xyz <= p.max(0)), axis=1)
        ix = np.flatnonzero(near)
        if len(ix):
            label[ix[winding(p, f, xyz[ix]) > 0.5]] = i
    return label


def neighbor(grid, indices, direction):
    q = (indices + direction).T
    return grid[tuple(q)]


def assemble_step(sk, xyz, label, delta, next_id, u, diag, rhs):
    faces, dist = sk.cast(xyz[u], np.broadcast_to(delta, (len(u), 3)))
    hit = faces >= 0
    conductance = np.linalg.norm(delta) / np.maximum(dist[hit], np.linalg.norm(delta) * 0.005)
    diag[hit] += conductance
    rhs[np.flatnonzero(hit), sk.owner[faces[hit]]] += conductance
    full = ~hit & (next_id >= 0)
    diag[full] += 1.0
    fixed = full & (label[next_id] >= 0)
    rhs[np.flatnonzero(fixed), label[next_id[fixed]]] += 1.0
    return full & ~fixed


def system(mask, ijk, xyz, label, sk, h, n):
    grid = np.full(mask.shape, -1, int)
    grid[mask] = np.arange(len(xyz))
    u = np.flatnonzero(label < 0)
    renum = np.cumsum(label < 0) - 1
    rhs = np.zeros((len(u), n))
    diag = np.zeros(len(u))
    links = []
    for direction in DIRS:
        ix = neighbor(grid, ijk[u], direction)
        free = assemble_step(sk, xyz, label, h * direction, ix, u, diag, rhs)
        links.append((np.flatnonzero(free), renum[ix[free]]))
    i, j = np.concatenate([lhs for lhs, _ in links]), np.concatenate([rhs for _, rhs in links])
    adjacency = sp.csr_matrix((np.ones(len(i)), (i, j)), shape=(len(u), len(u)))
    return sp.diags(diag) - adjacency, rhs, u


def solve_field(d, h):
    parts = list(raw(d))
    sk = Skeleton(parts)
    origin, mask, ijk, xyz = lattice(d["x"], d["f"], h)
    labels = solid_labels(parts, xyz)
    A, rhs, u = system(mask, ijk, xyz, labels, sk, h, len(parts))
    values = np.eye(len(parts))[labels]
    lu = splu(A.tocsc())
    for k in range(0, len(parts), 4):
        values[u, k : k + 4] = lu.solve(rhs[:, k : k + 4])
    residual = np.max(abs(A @ values[u] - rhs))
    if not np.isfinite(values).all() or residual >= 1e-8 or np.max(abs(values.sum(1) - 1)) >= 1e-6:
        raise ValueError("Harmonic field did not satisfy its boundary conditions.")
    return origin, mask, values.astype(np.float32)
