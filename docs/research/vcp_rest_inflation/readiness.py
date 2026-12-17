"""First-release feasibility checks on the strip and saved footprints, in millimetres."""

import sys
from pathlib import Path

import numpy as np
from probe import CASES, distances, elements, stiffness
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve


def simple_cut(faces, progress, station):
    """A regular level must form a single open chain of crossed triangle edges."""
    if np.any(progress == station):
        raise ValueError("Choose a regular level away from vertex ties.")
    high = progress[faces] > station
    crossed = high != np.roll(high, -1, axis=1)
    edges = np.stack((faces, np.roll(faces, -1, axis=1)), axis=2)[crossed]
    nodes, ids, counts = np.unique(
        np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    if np.count_nonzero(counts == 1) != 2 or np.any(counts > 2):
        return False
    i, j = ids.reshape(-1, 2).T
    graph = coo_matrix((np.ones_like(i), (i, j)), shape=(len(nodes), len(nodes)))
    return connected_components(graph, directed=False, return_labels=False) == 1


def edge_band(distance, width):
    x = np.minimum(distance / width, 1)
    return x**2 * (3 - 2 * x)


def beta(u, peak, concentration):
    left = (u / peak) ** (concentration * peak)
    right = ((1 - u) / (1 - peak)) ** (concentration * (1 - peak))
    return left * right


def superellipse(v, apex, exponent):
    offset = np.where(v < apex, (apex - v) / (1 + apex), (v - apex) / (1 - apex))
    return (1 - offset**exponent) ** (1 / exponent)


def screen(mass, stiffness_matrix, free, length):
    system = diags(mass) + length**2 * stiffness_matrix
    values = np.zeros_like(mass)
    values[free] = spsolve(system[free][:, free], mass[free])
    residual = (system @ values - mass)[free]
    relative = np.linalg.norm(residual) / np.linalg.norm(mass[free])
    assert relative < 1e-9 and values.min() >= -1e-9 and values.max() <= 1 + 1e-9
    return values.clip(0, 1), relative


def fields(xyz, faces, u, scale=1.0):
    mass, edges, cot = elements(xyz, faces)
    distance = distances(xyz, edges)
    band = edge_band(distance, 10 * scale)
    q, error = screen(mass, stiffness(edges, cot), distance > 0, 9 * scale)
    shapes = np.array([band, band * beta(u, 0.34, 4), np.sqrt(q)])
    assert np.isfinite(shapes).all() and shapes.min() >= 0 and shapes.max() <= 1 + 1e-9
    assert np.all(shapes[:, distance == 0] == 0)
    return shapes, error


def strip():
    i, j = np.indices((97, 37))
    xyz = np.column_stack((160 * i.ravel() / 96, 52 * j.ravel() / 36, np.zeros(i.size)))
    first = np.arange(i.size).reshape(i.shape)[:-1, :-1].ravel()
    corners = first[:, None] + [0, 37, 38, 1]
    faces = np.vstack((corners[:, [0, 1, 2]], corners[:, [0, 2, 3]]))
    return xyz, faces, i.ravel() / 96, j.ravel() / 18 - 1


def check_strip():
    xyz, faces, u, v = strip()
    assert simple_cut(faces, u, 0.502)
    cutout = np.all(abs(v[faces]) > 0.1, axis=1) | np.all(abs(u[faces] - 0.5) > 0.1, axis=1)
    assert not simple_cut(faces[cutout], u, 0.502)
    shapes, _ = fields(xyz, faces, u)
    scaled, _ = fields(xyz / 1000, faces, u, 0.001)
    np.testing.assert_allclose(scaled, shapes, atol=1e-10)
    np.testing.assert_allclose(beta(u, 0.34, 4), beta(1 - u, 0.66, 4))
    np.testing.assert_allclose(superellipse(np.array([-1, 0.25, 1]), 0.25, 3.8), [0, 1, 0])
    section = (4 * u * (1 - u)) ** 0.7 * superellipse(v, 0.25, 3.8)
    np.testing.assert_allclose(section, (4 * u * (1 - u)) ** 0.7 * superellipse(-v, -0.25, 3.8))
    assert section.min() == 0 and 0.99 < section.max() <= 1


def inspect(path, name):
    with np.load(path, allow_pickle=False) as data:
        xyz, faces, u = (data[key] for key in ("V", "F", "u"))
    count = sum(simple_cut(faces, u, k / 20) for k in range(1, 20))
    shapes, error = fields(xyz, faces, u)
    print(name, f"{count}/19 simple cuts", shapes.max(axis=1).round(4), f"residual {error:.3g}")


if __name__ == "__main__":
    check_strip()
    for code, label in CASES.items():
        inspect(Path(sys.argv[1]) / f"shape_FMA{code}.npz", label)
