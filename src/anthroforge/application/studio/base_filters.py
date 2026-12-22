"""Fit a depth function on the existing ray chart without altering its samples."""
from dataclasses import dataclass
from functools import cached_property

import igl
import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve

from .chart import Chart, norm, validate_footprint, verify_chart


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
