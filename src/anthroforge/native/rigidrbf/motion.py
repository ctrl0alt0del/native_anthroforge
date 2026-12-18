"""Rigid motion, sign-aligned dual quaternions and compact affine residuals."""

from types import SimpleNamespace

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.sparse import csr_matrix
from scipy.spatial.distance import cdist
from scipy.spatial.transform import Rotation


def polynomial(x, y, h):
    t = x.mean(0)
    z = (x - t) / h
    axes = np.eye(3)
    if np.linalg.matrix_rank(z) < 3:
        _, s, vt = np.linalg.svd(z, full_matrices=False)
        axes = vt[s > s[0] * max(z.shape) * np.finfo(float).eps].T
    return np.c_[np.ones(len(x)), z @ axes], np.c_[np.ones(len(y)), ((y - t) / h) @ axes]


def plan(x, y, h):
    K = kernel(x, x, h)
    K.flat[:: len(x) + 1] += 1e-7
    L = cho_factor(K, lower=True, check_finite=False)
    P, H = polynomial(x, y, h)
    V = cho_solve(L, P)
    Z = np.linalg.solve(P.T @ V, V.T)
    return SimpleNamespace(L=L, B=csr_matrix(kernel(y, x, h)), Z=Z, H=H, P=P)


def interpolate(p, d):
    c = p.Z @ d
    w = cho_solve(p.L, d - p.P @ c)
    return p.B @ w + p.H @ c


def aligned_blend(W, dual):
    pivot = dual[np.asarray(W.argmax(axis=1)).ravel(), :4]
    rows = np.repeat(np.arange(W.shape[0]), np.diff(W.indptr))
    adjust = (dual[W.indices, :4] * pivot[rows]).sum(1) < 0
    if not adjust.any():
        return W @ dual
    signed = W.copy()
    signed.data[adjust] *= -1.0
    return signed @ dual


def aligned_faces(quats):
    sign = np.where((quats * quats[:, :1]).sum(2) < 0, -1.0, 1.0)
    return (quats * sign[:, :, None]).mean(1)


def motion(x, y):
    if np.max(abs(x - y)) < 1e-12:
        return np.eye(3), np.zeros(3), None
    xc, yc = x.mean(0), y.mean(0)
    u, _, v = np.linalg.svd((x - xc).T @ (y - yc))
    if np.linalg.det(u @ v) < 0:
        u[:, -1] *= -1.0
    q = u @ v
    t = yc - xc @ q
    d = y - (x @ q + t)
    return q, t, d if abs(d).max() > 1.0e-11 else None


def quat(q, t):
    v = Rotation.from_matrix(q.T).as_quat(canonical=True)
    dual = np.r_[v[3] * t + np.cross(t, v[:3]), -t @ v[:3]] * 0.5
    return np.r_[v, dual]


def rigid_map(x, dq):
    norm = np.linalg.norm(dq[:, :4], axis=1, keepdims=True)
    if np.any(norm < 1e-12):
        raise ValueError("Degenerate rotation blend.")
    dq = dq / norm
    v, s = dq[:, :3], dq[:, 3:4]
    d, c = dq[:, 4:7], dq[:, 7:]
    t = 2 * (s * d - c * v + np.cross(v, d))
    return Rotation.from_quat(dq[:, :4]).apply(x) + t


def kernel(x, y, h):
    m = cdist(y, x).T
    m /= h
    base = np.maximum(1 - m, 0.0)
    np.square(base, out=base)
    np.square(base, out=base)
    m *= 4
    m += 1
    m *= base
    return m
