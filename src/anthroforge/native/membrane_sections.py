"""Single-interval Superellipse sections in an arrow-aligned projection."""

import numpy as np

AMBIGUOUS = "Superellipse requires one continuous section across the sheet. Check forks and holes."


def unit(vector):
    length = np.linalg.norm(vector)
    if length <= 1e-12 or not np.isfinite(length):
        raise ValueError("Superellipse needs a clear direction on a non-folded strip.")
    return vector / length


def project(xyz, faces, axis):
    a, b, c = xyz[faces].transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    normal = unit(normals.sum(axis=0))
    if np.any(normals @ normal <= 0):
        raise ValueError("Superellipse cannot resolve a folded strip. Use a flatter sheet.")
    across = unit(np.cross(normal, axis))
    along = np.cross(across, normal)
    points = xyz - xyz.mean(axis=0)
    x, y = points @ along, points @ across
    if np.ptp(x) <= 1e-12:
        raise ValueError(AMBIGUOUS)
    return ((x - x.min()) / np.ptp(x)).round(8), y


def bank(u, y, first, last):
    """Each oriented bank must span [0,1] once, with no gaps or overlapping intervals."""
    moving = u[first] < u[last]
    order = np.argsort(u[first[moving]])
    a, b = first[moving][order], last[moving][order]
    if not len(a) or u[a[0]] != 0 or u[b[-1]] != 1:
        raise ValueError(AMBIGUOUS)
    if np.any(u[b[:-1]] != u[a[1:]]):
        raise ValueError(AMBIGUOUS)
    index = np.searchsorted(u[a], u, "right") - 1
    start, stop = a[index], b[index]
    t = (u - u[start]) / (u[stop] - u[start])
    return y[start] + t * (y[stop] - y[start])


def coordinates(xyz, faces, rim, axis):
    u, y = project(xyz, faces, axis)
    i, j = rim.T
    left, right = bank(u, y, i, j), bank(u, y, j, i)
    width = right - left
    inner = (u > 0) & (u < 1)
    inner[rim] = False
    if not inner.any() or np.any(width[inner] <= 1e-12):
        raise ValueError(AMBIGUOUS)
    v = np.ones_like(u)
    v[inner] = 2 * (y[inner] - left[inner]) / width[inner] - 1
    if np.any(abs(v) > 1 + 1e-7):
        raise ValueError(AMBIGUOUS)
    return u, v.clip(-1, 1)
