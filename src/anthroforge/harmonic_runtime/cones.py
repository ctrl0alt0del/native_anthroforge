import numpy as np
from scipy.optimize import linprog

from .geometry import normal, normals
from .tree import levels, morton


class NoOutwardRay(ValueError):
    def __init__(self, vertex):
        super().__init__(f"No outward ray for vertex {vertex}")
        self.vertex = vertex


def repair(vertex, faces):
    c = np.r_[np.zeros(3), -1.0]
    a = np.column_stack((-faces, np.ones(len(faces))))
    result = linprog(
        c, A_ub=a, b_ub=np.zeros(len(a)), bounds=[(-1, 1)] * 3 + [(None, None)], method="highs"
    )
    if not result.success or result.x[-1] < 1e-10:
        raise NoOutwardRay(vertex)
    return normal(result.x[:3])


def captured_axes(x, f):
    p = x[f]
    n = normal(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]))
    v = normals(x, f)
    ids = np.unique(f[((v[f] * n[:, None]).sum(2) < 0.35)])
    for i in ids:
        v[i] = repair(i, n[np.any(f == i, axis=1)])
    if not ((v[f] * n[:, None]).sum(2) > 0).all():
        raise ValueError("Guide contains a degenerate face or an invalid outward cone.")
    return n, v


class Capture:
    def __init__(self, x, f, rest):
        self.x, self.f, self.rest = x, f, rest
        self.fn, self.vn = captured_axes(x, f)
        self.order = np.argsort(morton(rest.mean(1)), kind="stable")
        self.leaves = 1 << ((len(rest) - 1) // 8).bit_length()
        self.ref = rest[self.order]
        self.guard = 1e-5

    def side_planes(self):
        tri = self.x[self.f]
        inward = normal(np.cross(self.fn[:, None], np.roll(tri, -1, axis=1) - tri))
        projected = self.vn[self.f] / (self.vn[self.f] * self.fn[:, None]).sum(2)[:, :, None]
        slopes = np.einsum("fek,fjk->fej", inward, projected).min(2)
        return inward - slopes[:, :, None] * self.fn[:, None]

    def refit(self, final):
        b = final[self.order]
        lo = levels(b.min(1) - 1e-10, self.leaves, np.minimum, np.inf)
        hi = levels(b.max(1) + 1e-10, self.leaves, np.maximum, -np.inf)
        return b, lo, hi
