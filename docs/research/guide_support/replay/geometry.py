"""Reference support coordinates in mm. Inputs are current parent samples, never last output."""

import numpy as np


class Review(ValueError):
    """No safe candidate under the declared assumptions."""


def length(a):
    return np.linalg.norm(a, axis=-1)


def unit(a):
    d = length(a)
    if not np.all(np.isfinite(d)) or np.any(d < 1e-9):
        raise Review("Undefined direction")
    return a / d[..., None]


def dot(a, b):
    return np.sum(a * b, axis=-1)


def material(vertices, indices, weights):
    """Barycentric anchors or sparse cage rows, one row per output sample."""
    if indices.size and (indices.min() < 0 or indices.max() >= len(vertices)):
        raise Review("Attachment index outside its parent")
    if np.any(weights < -1e-8) or not np.allclose(weights.sum(1), 1, rtol=0, atol=1e-8):
        raise Review("Invalid material weights")
    return np.einsum("ij,ijk->ik", weights, vertices[indices])


def frame(origin, along, across):
    x = unit(along - origin)
    z = unit(np.cross(x, across - origin))
    return np.stack((x, np.cross(z, x), z), axis=-1)


def solid(local, triad, scale=(1., 1., 1.)):
    """R. Coordinates in the frame of an ordered parent triad."""
    if np.any(np.asarray(scale) <= 0):
        raise Review("Invalid structural dimensions")
    return triad[0] + (local * scale) @ frame(*triad).T


def ring_normal(loop):
    centered = loop - loop.mean(0)
    return unit(np.cross(centered, np.roll(centered, -1, axis=0)).sum(0))


def spacer(lower, upper, v, bulge):
    """J. Corresponding ring samples, v of shape (stations, 1, 1)."""
    axis = unit(ring_normal(lower) + ring_normal(upper))
    if (dot(upper - lower, axis) <= 0).any():
        raise Review("Crossed endplates")
    radius = (lower + upper) / 2
    radius -= radius.mean(0)
    radial = unit(radius - dot(radius, axis)[:, None] * axis)
    return (1 - v) * lower + v * upper + 4 * v * (1 - v) * bulge * radial


def span(left, right, v, crown, side):
    """S. Rail arrays (u,3), v of shape (stations,1,1). Explicit signed side vector."""
    tangent = np.gradient((left + right) / 2, axis=0)
    normal = unit(np.cross(tangent, right - left))
    if np.any(dot(normal, side) <= 0):
        raise Review("Swapped rails or material side")
    return (1 - v) * left + v * right + 4 * v * (1 - v) * crown * normal


def belly(uv, peak, exponents, residual):
    """M. Normalized longitudinal beta and parabolic transverse profile."""
    a, b = exponents
    if a <= 0 or b <= 0 or peak < 0 or np.any(abs(residual) > 1):
        raise Review("Invalid muscle profile")
    u, w = uv.T
    if np.any((u < 0) | (u > 1) | (abs(w) > 1)):
        raise Review("Outside the muscle chart")
    mode = a / (a + b)
    longitudinal = (u / mode) ** a * ((1 - u) / (1 - mode)) ** b
    return peak * longitudinal * (1 - w ** 2) * (1 + residual)


def pad(uv, center, axes, height):
    """P. One compact material kernel, without implicit overlap summation."""
    if min(axes) <= 0 or height < 0:
        raise Review("Invalid pad dimensions")
    radial = ((uv - center) / axes) ** 2
    return height * np.maximum(0, 1 - radial.sum(1)) ** 2


def perpendicular(t, hint):
    return unit(hint - dot(t, hint) * t)


def transport(a, b, x):
    """Minimal rotation of section axis x between unit tangents a and b."""
    cosine = dot(a, b)
    if cosine < -1 + 1e-7:
        raise Review("Ambiguous reversal of the route")
    v = np.cross(a, b)
    first = np.cross(v, x)
    return perpendicular(b, x + first + np.cross(v, first) / (1 + cosine))


def sweep(path, hint, radii, angles):
    """T. Fixed station identities. Supply a unit hint from the current parent."""
    if np.min(radii) <= 0 or np.any(length(np.diff(path, axis=0)) < 1e-9):
        raise Review("Collapsed section or route")
    t = unit(np.gradient(path, axis=0))
    axes = [perpendicular(t[0], hint)]
    for a, b in zip(t[:-1], t[1:], strict=True):
        axes.append(transport(a, b, axes[-1]))
    x = np.asarray(axes)
    rings = np.stack((x, np.cross(t, x)), axis=1) * radii[:, :, None]
    circle = np.stack((np.cos(angles), np.sin(angles)))
    return path[:, None, :] + np.einsum("sij,ip->spj", rings, circle)


def closed_volume(p, triangles):
    a, b, c = (p - p.mean(0))[triangles].transpose(1, 0, 2)
    return dot(a, np.cross(b, c)).sum() / 6


def chamber(cage, ids, weights, triangles, center, desired=None):
    """V. Free closed template with positive outward winding. Optional exact bulk rule."""
    q = material(cage, ids, weights)
    volume = closed_volume(q, triangles)
    if volume <= 0 or (desired is not None and desired <= 0):
        raise Review("Invalid signed volume or target")
    if desired is None:
        return q
    return center + (q - center) * np.cbrt(desired / volume)


def clearance(p, q, n, minimum):
    """I. q is the current matching point on a locally planar opposing surface."""
    gap = dot(q - p, unit(n))
    if np.any(gap < minimum):
        raise Review("Interface clearance violated")
    return gap


def tether(a, b, low, high):
    distance = length(a - b)
    if not np.all((low <= distance) & (distance <= high)):
        raise Review("Tether outside allowed range")
    return distance
