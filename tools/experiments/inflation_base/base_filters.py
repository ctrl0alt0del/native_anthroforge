"""Fit a depth function on the existing ray chart without altering its samples."""
from dataclasses import dataclass
from functools import cached_property

import igl
import numpy as np
from chart import Chart, norm, validate_footprint, verify_chart
from scipy.linalg import null_space
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve
from scipy.spatial.distance import cdist
from scipy.special import xlogy


def landmarks(uv, count):
    if not 3 <= count <= len(uv):
        raise ValueError('Need between three and N distinct controls')
    nearest = norm(uv - uv.mean(axis=0))
    chosen = []
    for i in range(count):
        j = np.argmax(nearest)
        if nearest[j] <= 0:
            raise ValueError('Repeated control location')
        chosen.append(j)
        distances = norm(uv - uv[j])
        nearest = distances if i == 0 else np.minimum(nearest, distances)
    return np.array(chosen)


def thin_plate(uv, height, count):
    coords = (uv - uv.mean(axis=0)) / np.ptp(uv, axis=0).max()
    ids = landmarks(coords, count)
    affine = np.column_stack((np.ones(len(uv)), coords))
    radius = cdist(coords, coords[ids])
    kernel = xlogy(radius ** 2, radius)
    weights = null_space(affine[ids].T)
    design = np.column_stack((affine, kernel @ weights))
    coeff, _, rank, _ = np.linalg.lstsq(design, height, rcond=None)
    if rank != count:
        raise ValueError('Singular thin plate fit')
    return design @ coeff


@dataclass
class DepthField:
    fit: dict

    def __post_init__(self):
        self.b, self.f = self.fit['b'], self.fit['f']
        self.chart = Chart(self.fit['origin'], self.fit['axis'], self.fit['divergence'])
        self.rim = validate_footprint(self.fit['a'], self.f)
        self.uv = self.chart.project(self.b)
        verify_chart(self.uv, self.f, self.rim)
        self.z = (self.b - self.chart.origin) @ self.chart.axis
        self.d = self.fit['direction']
        if not np.allclose(self.chart.rays(self.b), self.d, atol=1e-9, rtol=0):
            raise ValueError('Inconsistent projection rays')

    @cached_property
    def bending(self):
        return igl.hessian_energy(self.uv, self.f)

    @cached_property
    def pitch(self):
        i, j = igl.edges(self.f).T
        return np.median(norm(self.uv[i] - self.uv[j]))

    def smooth(self, steps, pin):
        free = np.ones(len(self.z), dtype=bool)
        if pin:
            free[self.rim] = False
        return self.filter_values(self.z, steps, free)

    def filter_values(self, values, steps, free):
        scale = steps * self.pitch
        mass = diags(igl.massmatrix(self.uv, self.f, igl.MASSMATRIX_TYPE_BARYCENTRIC).diagonal())
        matrix = (mass + scale ** 4 * self.bending).tocsc()
        delta = np.zeros_like(values)
        rhs = -scale ** 4 * (self.bending @ values)
        delta[free] = spsolve(matrix[free][:, free], rhs[free])
        return values + delta

    def anchored(self, count):
        gap = cdist(self.uv, self.uv[self.rim]).min(axis=1)
        for _ in range(count):
            if gap.max() <= 0:
                raise ValueError('No free interior controls')
            center = self.uv[gap.argmax()]
            gap = np.minimum(gap, norm(self.uv - center))
        free = gap > 0
        result = self.z.copy()
        q = self.bending
        rhs = -(q[free][:, ~free] @ self.z[~free])
        result[free] = spsolve(q[free][:, free].tocsc(), rhs)
        return result

    def move(self, z):
        along = (z - self.z) / (self.d @ self.chart.axis)
        moved = self.b + along[:, None] * self.d
        self.validate(moved)
        return moved, along

    def validate(self, surface):
        uv = self.chart.project(surface)
        if not np.isfinite(surface).all() or not np.allclose(uv, self.uv, atol=1e-8, rtol=0):
            raise ValueError('Moved off the original projection rays')
        verify_chart(uv, self.f, self.rim)

    def variants(self):
        yield 'span', self.z
        yield 'outer', self.z
        for steps in (1, 2, 4):
            yield f'smooth-{steps}', self.smooth(steps, False)
        for steps in (.5, 1, 2):
            yield f'pinned-{steps}', self.smooth(steps, True)
        for count in (16, 32, 64, 128):
            yield f'plate-{count}', thin_plate(self.uv, self.z, count)
        for count in (0, 16, 32, 64):
            yield f'anchors-{count}', self.anchored(count)
