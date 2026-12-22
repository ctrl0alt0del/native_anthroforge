"""Sharpen relief measured on the neutral outer surface, preserving signed shell volume."""
import igl
import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import factorized

MAX_CONTRAST = .44


def high_pass(mass, laplace, free, length):
    matrix = (mass - length**2*laplace).tocsc()
    solve = factorized(matrix[free][:, free])

    def residual(surface):
        result = np.zeros_like(surface)
        result[free] = solve(-length**2*(laplace @ surface)[free])
        return result

    return residual


def fade(t):
    s = np.clip(t, 0., 1.)
    return s*s*(3-2*s)


def relief(fit, height, sheet):
    base, f, d = fit['b'], fit['f'], fit['direction']
    top = base + d*height[:, None]
    free = sheet.distance > 0
    if not free.any():
        return np.zeros_like(height), np.zeros_like(height)
    radius = np.percentile(sheet.distance[free], 95)
    mass = diags(igl.massmatrix(base, f, igl.MASSMATRIX_TYPE_BARYCENTRIC).diagonal())
    laplace = igl.cotmatrix(base, f)
    noise = high_pass(mass, laplace, free, .065*radius)
    residual = high_pass(mass, laplace, free, .25*radius)
    band = residual(residual(top-noise(top)))
    offset = np.einsum('ij,ij->i', band, d)
    scale = max(np.median(height[free]), 1.e-12)
    return MAX_CONTRAST*np.tanh(5*offset/scale), fade(sheet.distance/(.65*radius))


def triple(a, b, c):
    return np.einsum('ij,ij->i', a, np.cross(b, c))


class TopVolume:
    """Only the top moves. Expand six times its signed volume in the ray heights."""

    def __init__(self, fit):
        b, f, d = fit['b'], fit['f'], fit['direction']
        b = b-b.mean(axis=0)
        self.i, self.j, self.k = f.T
        self.cubic = triple(d[self.i], d[self.j], d[self.k])
        u, v, w = (np.roll(f, -shift, axis=1).ravel() for shift in range(3))
        self.linear = np.bincount(u, weights=triple(d[u], b[v], b[w]), minlength=len(b))
        self.u, self.v = u, v
        self.quadratic = triple(d[u], d[v], b[w])

    def third(self, h):
        return self.cubic @ (h[self.i]*h[self.j]*h[self.k])

    def value(self, h):
        return self.linear @ h + self.quadratic @ (h[self.u]*h[self.v]) + self.third(h)

    def balance(self, before, changed, weight):
        # V(changed + t*weight) - V(before) is cubic, even for diverging rays.
        center = self.value(changed)
        plus, minus = self.value(changed+weight), self.value(changed-weight)
        c3 = self.third(weight)
        c2 = .5*(plus+minus)-center
        c1 = .5*(plus-minus)-c3
        c0 = center-self.value(before)
        roots = np.roots([c3, c2, c1, c0])
        usable = [z.real for z in roots if abs(z.imag) < 1e-9 and abs(z.real) <= MAX_CONTRAST+1e-9]
        if len(usable) != 1:
            raise ValueError('Cannot preserve volume. Reduce definition or revise the base.')
        return changed+usable[0]*weight


class Definition:
    def __init__(self, fit, contrast, mask):
        self.contrast, self.mask = contrast, mask
        self.volume = TopVolume(fit)

    def apply(self, height, amount):
        weight = height*self.mask
        changed = height + amount*weight*self.contrast
        if np.array_equal(height, changed):
            return height
        return self.volume.balance(height, changed, weight)
