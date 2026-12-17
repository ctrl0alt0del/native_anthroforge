"""Vectorized rest-height factors on an ordered triangular sheet."""

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import dijkstra
from scipy.sparse.linalg import spsolve


def sheet_edges(faces):
    # Pack the native 32-bit vertex indices to sort undirected edges only once.
    start = faces.ravel().astype(np.int64, copy=False)
    end = np.roll(faces, -1, axis=1).ravel()
    keys = (np.minimum(start, end) << 32) | np.maximum(start, end)
    unique, index, count = np.unique(keys, return_index=True, return_counts=True)
    if np.any(count > 2) or not np.any(count == 1):
        raise ValueError("Inflation requires an open sheet with a manifold boundary.")
    boundary = index[count == 1]
    rim = np.column_stack((start[boundary], end[boundary]))
    return (unique >> 32, unique & 0xFFFFFFFF), rim


def rim_edges(faces):
    return sheet_edges(faces)[1]


def rim_distance(graph, rim):
    distance = dijkstra(graph, indices=np.unique(rim), min_only=True)
    if not np.isfinite(distance).all() or np.any(graph.data <= 0):
        raise ValueError("Check the Membrane for disconnected regions or collapsed edges.")
    return distance


def edge_band(distance, width, power):
    x = np.minimum(distance / width, 1.0)
    return (x * x * (3 - 2 * x)) ** power


def beta(progress, peak, concentration):
    u = np.asarray(progress)
    # Weighted averages of unit progress can overshoot an endpoint by a few ulps.
    tolerance = 32 * np.finfo(float).eps
    if not np.all((-tolerance <= u) & (u <= 1 + tolerance)):
        raise ValueError("Beta requires directional progress between 0 and 1.")
    interior = (u > 0) & (u < 1)
    x = u[interior]
    left = peak * (np.log(x) - np.log(peak))
    right = (1 - peak) * (np.log1p(-x) - np.log1p(-peak))
    result = np.zeros(u.shape)
    result[interior] = np.exp(np.minimum(0, concentration * (left + right)))
    return result


def superellipse(u, v, apex, exponent, power):
    offset = np.where(v < apex, (apex - v) / (1 + apex), (v - apex) / (1 - apex))
    section = (1 - offset**exponent) ** (1 / exponent)
    return (4 * u * (1 - u)) ** power * section


def operators(xyz, faces):
    a, b, c = xyz[faces].transpose(1, 0, 2)
    twice_area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    if not np.all(twice_area > 0):
        raise ValueError("Screened Poisson requires nondegenerate triangles.")
    mass = np.bincount(faces.ravel(), np.repeat(twice_area / 6, 3), minlength=len(xyz))
    i, j, k = faces.T
    first, second, other = np.r_[i, j, k], np.r_[j, k, i], np.r_[k, i, j]
    e1, e2 = xyz[first] - xyz[other], xyz[second] - xyz[other]
    cot = np.einsum("ij,ij->i", e1, e2) / (2 * np.tile(twice_area, 3))
    off = coo_matrix((cot, (first, second)), shape=(len(xyz), len(xyz))).tocsr()
    adjacency = off + off.T
    stiffness = diags(np.asarray(adjacency.sum(axis=1)).ravel()) - adjacency
    return mass, stiffness


def screened_poisson(operators, rim, length):
    mass, stiffness = operators
    free = np.ones(len(mass), dtype=bool)
    free[rim] = False
    if not free.any() or not np.all(mass > 0):
        raise ValueError("Screened Poisson needs interior samples. Refine the Membrane.")
    system = diags(mass) + length**2 * stiffness
    matrix = system[free][:, free]
    values = np.zeros_like(mass)
    values[free] = solve(matrix, mass[free])
    return values


def solve(matrix, rhs):
    q = spsolve(matrix, rhs)
    error = np.linalg.norm(matrix @ q - rhs)
    if not np.isfinite(q).all() or not error <= 1e-8 * np.linalg.norm(rhs):
        raise ValueError("Screened Poisson failed to converge. Check the sheet and length.")
    if q.min() < -1e-8 or q.max() > 1 + 1e-8:
        raise ValueError("Screened Poisson exceeded the thickness bounds. Check mesh quality.")
    return q.clip(0, 1)
