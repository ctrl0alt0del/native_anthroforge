"""Longitudinal profiles, material frames and paired oblique offsets for rest sheets."""

import numpy as np


def principal_axis(xyz, faces, outline):
    # Area weights keep a locally dense triangulation from choosing the long axis.
    a, b, c = xyz[faces].transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    if not np.all(area > 0):
        raise ValueError("The membrane needs nondegenerate triangles for its length axis.")
    center = np.average((a + b + c) / 3, axis=0, weights=area)
    vertices = xyz[faces] - center
    # Exact area second moment of each linear triangle, up to a common factor.
    samples = np.concatenate((vertices, vertices.sum(axis=1, keepdims=True)), axis=1)
    moment = np.einsum("nki,nkj,n->ij", samples, samples, area)
    values, axes = np.linalg.eigh(moment)
    basis = axes[:, values >= values[-1] * (1 - 1e-8)]
    return oriented(basis, center - outline)


def oriented(basis, witnesses):
    # Orient away from the first well separated outline landmark, including after reflection.
    vectors = (witnesses @ basis) @ basis.T
    lengths = np.linalg.norm(vectors, axis=1)
    if lengths.max() <= 1e-12:
        raise ValueError("Cannot orient the membrane. Draw a direction arrow.")
    index = np.flatnonzero(lengths >= .5 * lengths.max())[0]
    return vectors[index] / lengths[index]


def stations(xyz, axis):
    along = (xyz - xyz.mean(axis=0)) @ axis
    span = np.ptp(along)
    if not np.isfinite(span) or span <= 1e-12:
        raise ValueError("The membrane requires a nonzero length axis.")
    return (along - along.min()) / span


def transverse(normal, axis, outline):
    # Preserve handedness under mirroring by using the ordered outline.
    ring = outline - outline.mean(axis=0)
    area = np.cross(ring, np.roll(ring, -1, axis=0)).sum(axis=0)
    across = np.cross(normal, axis)
    if normal.mean(axis=0) @ area < 0:
        across *= -1
    lengths = np.linalg.norm(across, axis=1, keepdims=True)
    if np.any(lengths <= 1e-12):
        raise ValueError("The spoke axis is normal to the sheet. Adjust its direction arrow.")
    return across / lengths


def elliptic_bank(distance, width):
    fraction = np.minimum(distance / width, 1.)
    return np.sqrt(fraction * (2 - fraction))


def density(u, spacing, balance):
    center = (1 - spacing) / 2
    first = np.exp(-3.25 * ((u - center) / center)**2)
    second = np.exp(-3.25 * ((1 - u - center) / center)**2)
    return first + balance * second


def lobe_profile(u, spacing, balance):
    center = (1 - spacing) / 2
    ends = density(np.array([0., 1.]), spacing, balance)

    def level(t):
        threshold = (1 - t) * ends[0] + t * ends[1]
        return np.log(density(t, spacing, balance) / threshold)

    # Normalize the analytic axial function independently of the tessellation.
    sample = np.r_[np.linspace(0, 1, 2049), center, 1 - center]
    peak = level(sample).max()
    return np.sqrt(np.clip(level(u) / peak, 0, 1))


def spoke_profile(u):
    return (4 * u * (1 - u)) ** .55


def spoke_vector(normal, across, tilt, height):
    direction = normal + np.tan(tilt) * across
    return height[:, None] * direction
