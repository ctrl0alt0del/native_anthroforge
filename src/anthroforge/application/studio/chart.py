"""Central or parallel projection certificates for triangular guide patches, in mm."""
from dataclasses import dataclass

import igl
import numpy as np
from scipy.optimize import minimize


def norm(v):
    return np.linalg.norm(v, axis=-1)


def unit(v):
    return v / norm(v)[..., None]


def face_vectors(p, f):
    a, b, c = p[f].transpose(1, 0, 2)
    return np.cross(b - a, c - a)


def basis(d):
    across = unit(np.cross(d, np.eye(3)[np.argmin(abs(d))]))
    return np.stack([across, np.cross(d, across)], axis=1)


def orientation(a, b, c):
    i = b - a
    j = c - a
    return i[..., 0] * j[..., 1] - i[..., 1] * j[..., 0]


def touches(a, b, c, d):
    left = orientation(a, b, c) * orientation(a, b, d)
    right = orientation(c, d, a) * orientation(c, d, b)
    return (left <= 0) & (right <= 0)


def simple(poly):
    nxt = np.roll(poly, -1, axis=0)
    lo, hi = np.minimum(poly, nxt), np.maximum(poly, nxt)
    i, j = np.triu_indices(len(poly), 2)
    keep = (j-i < len(poly)-1) & (lo[i] <= hi[j]).all(1) & (lo[j] <= hi[i]).all(1)
    i, j = i[keep], j[keep]
    return not touches(poly[i], nxt[i], poly[j], nxt[j]).any()


def verify_chart(uv, f, rim):
    a, b, c = uv[f].transpose(1, 0, 2)
    if np.min(orientation(a, b, c)) <= 1e-10:
        raise ValueError("Projected triangle is reversed or collapsed")
    if not simple(uv[rim]):
        raise ValueError("Projected rim is not simple")


@dataclass(frozen=True)
class Chart:
    origin: np.ndarray
    axis: np.ndarray
    divergence: float

    def project(self, points):
        x = points - self.origin
        depth = 1 + self.divergence * (x @ self.axis)
        if depth.min() < 0.05:
            raise ValueError("Reference reaches the projection center")
        return (x @ basis(self.axis)) / depth[:, None]

    def rays(self, points):
        return unit(self.axis + self.divergence * (points - self.origin))


def coefficients(a, f):
    vectors = face_vectors(a, f)
    w = norm(vectors)
    n = unit(vectors)
    mid = a[f].mean(1)
    center = np.average(mid, axis=0, weights=w)
    scale = np.sqrt(w.sum() / 2.)
    x = (mid - center) / scale
    return center, scale, x, n, w / w.sum()


def preferred(x, n, w):
    cross = np.eye(3)[None, :, :] - n[:, None, :] * n[:, :, None]
    m = np.concatenate((cross, (cross @ x[..., None])), axis=2)
    q = np.einsum("ijk,ijl,i->kl", m, m, w)
    return q + np.diag([.2, .2, .2, .03])


def projection(a, f, parallel=False):
    center, scale, x, n, w = coefficients(a, f)
    mean = unit(w @ n)
    q = preferred(x, n, w)
    linear = np.r_[mean * .2, 0.]
    m = np.c_[n, np.sum(n * x, axis=1)]
    limits = [(None, None)] * 3 + [(0., 0. if parallel else 3.)]
    condition = dict(type="ineq", fun=lambda z: m @ z - .12, jac=lambda z: m)
    opt = minimize(lambda z: z @ q @ z / 2 - linear @ z, np.r_[mean, 0.],
                   jac=lambda z: q @ z - linear, constraints=condition, bounds=limits,
                   method="SLSQP")
    if not opt.success or norm(opt.x[:3]) < 1.e-8:
        raise ValueError("No suitable projection")
    return Chart(center, unit(opt.x[:3]), opt.x[3] / (scale * norm(opt.x[:3])))


def validate_footprint(a, f):
    if not np.isfinite(a).all() or not len(f) or f.shape[1:] != (3,):
        raise ValueError("Expected a finite triangular footprint")
    if not np.array_equal(np.unique(f), np.arange(len(a))):
        raise ValueError("Invalid or unused indices")
    directed = np.column_stack([f.ravel(), np.roll(f, -1, axis=1).ravel()])
    if len(np.unique(directed, axis=0)) != len(directed):
        raise ValueError("Duplicate faces or inconsistent orientation")
    if not igl.is_edge_manifold(f)[0] or not igl.is_vertex_manifold(f).all():
        raise ValueError("Footprint must be manifold")
    if igl.facet_components(f)[0] != 1 or igl.euler_characteristic(f) != 1:
        raise ValueError("Needs a single disk footprint")
    if norm(face_vectors(a, f)).min() <= 1e-10:
        raise ValueError("Degenerate footprint")
    return igl.boundary_loop(f)
