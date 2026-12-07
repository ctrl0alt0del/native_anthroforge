import numpy as np
from igl.predicates import find_intersections
from scipy import sparse as sp
from scipy.optimize import minimize

from .geometry import normal
from .patch import pairs, patch_vertices


def triangle_axes(a, b):
    e = np.roll(a, -1, axis=1) - a
    g = np.roll(b, -1, axis=1) - b
    n = normal(np.cross(e[:, 0], e[:, 1]))
    m = normal(np.cross(g[:, 0], g[:, 1]))
    cross = np.cross(e[:, :, None], g[:, None]).reshape(-1, 9, 3)
    return normal(
        np.concatenate(
            [n[:, None], m[:, None], cross, np.cross(e, n[:, None]), np.cross(g, m[:, None])],
            axis=1,
        )
    )


def choose_axes(a, b, rest, solid):
    axes = triangle_axes(a, b)
    if solid:
        axes = axes[:, :2]
    else:
        sign = np.einsum("ik,ijk->ij", rest, axes)
        axes *= np.where(sign >= 0, 1.0, -1.0)[:, :, None]
    u = np.einsum("ivk,iak->iav", a, axes).min(2)
    v = np.einsum("ivk,iak->iav", b, axes).max(2)
    gap = np.where(np.linalg.norm(axes, axis=2) > 0.9, u - v, -1e20)
    return axes[np.arange(len(a)), gap.argmax(1)]


def inequalities(x, rest, c, ids, solid, margin):
    i, j = ids.T
    a = c.f[i]
    b = c.faces[j] if solid else c.f[j]
    v = c.points[b] if solid else x[b]
    direction = None if solid else rest[a].mean(1) - rest[b].mean(1)
    n = choose_axes(x[a], v, direction, solid)
    depth = margin - np.einsum("iuvk,ik->iuv", x[a][:, :, None] - v[:, None], n)
    i, j, k = np.nonzero(depth > 0.0)
    right = np.full(len(i), -1) if solid else b[i, k]
    keep = a[i, j] != right
    return a[i, j][keep], right[keep], n[i][keep], depth[i, j, k][keep]


def contact_set(c, x, rest, margin):
    _, b, _ = find_intersections(x, c.f, c.points, c.faces)
    s = pairs(x, c.f)
    blocks = []
    for rows, solid in ((b, True), (s, False)):
        if len(rows):
            canonical = rows if solid else np.sort(rows, axis=1)
            order = np.lexsort((canonical[:, 1], canonical[:, 0]))
            blocks.append(inequalities(x, rest, c, canonical[order], solid, margin))
    combined = tuple(np.concatenate(col) for col in zip(*blocks, strict=True))
    return combined, len(s), len(b)


def matrix(rows, mask):
    left, right, n, depth = rows
    loc = np.cumsum(mask) - 1
    moving = right >= 0
    verts = np.r_[left, right[moving]]
    coeff = np.vstack([n, -n[moving]])
    cols = 3 * loc[verts, None] + np.arange(3)
    rid = np.r_[np.arange(len(left)), np.flatnonzero(moving)]
    return sp.coo_matrix(
        (coeff.ravel(), (np.repeat(rid, 3), cols.ravel())), shape=(len(left), 3 * int(mask.sum()))
    ).tocsr()


def objective(delta, A, P, depth):
    active = np.maximum(0.0, depth - A @ delta)
    prior = P @ delta
    energy = 0.5 * (active @ active + delta @ prior)
    return energy, prior - A.T @ active


def update(x, adj, lap, rows):
    left, right, _, depth = rows
    mask = patch_vertices(adj, np.unique(np.r_[left, right[right >= 0]]), 2)
    A = matrix(rows, mask)
    L = lap[mask][:, mask] + 0.2 * sp.eye(mask.sum())
    P = 0.015 * sp.kron(L, sp.eye(3), format="csr")
    result = minimize_displacement(A, P, depth)
    x = x.copy()
    x[mask] += result.reshape(-1, 3)
    return x


def minimize_displacement(A, P, depth):
    result = minimize(
        objective,
        np.zeros(A.shape[1]),
        args=(A, P, depth),
        method="L-BFGS-B",
        jac=True,
        options={"maxiter": 90, "ftol": 1e-12},
    )
    return result.x
