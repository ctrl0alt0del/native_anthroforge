"""Offline sensitivity analysis of the project's saved shape probes, in mm."""

import hashlib
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import nnls
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import dijkstra
from scipy.sparse.linalg import spsolve

CASES = {
    "22354": "Sartorius",
    "13398": "Serratus anterior",
    "22548": "Extensor digitorum longus",
    "38479": "Flexor digitorum profundus",
    "38501": "Extensor digitorum",
}
STEP = 0.5
REACH = 50.0


def elements(xyz, faces):
    a, b, c = xyz[faces].transpose(1, 0, 2)
    twice_area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    assert (twice_area > 0).all()
    mass = np.bincount(faces.ravel(), weights=np.repeat(twice_area / 6, 3))
    i, j, k = faces.T
    edges = np.stack([np.r_[i, j, k], np.r_[j, k, i]], axis=1)
    vertex = xyz[np.r_[k, i, j]]
    a, b = xyz[edges].transpose(1, 0, 2)
    half_cot = ((a - vertex) * (b - vertex)).sum(axis=1) / (2 * np.tile(twice_area, 3))
    return mass, edges, half_cot


def stiffness(edges, half_cot):
    i, j = edges.T
    size = int(edges.max()) + 1
    off = coo_matrix((half_cot, (i, j)), shape=(size, size)).tocsr()
    both = off + off.T
    return diags(np.asarray(both.sum(axis=1)).ravel()) - both


def distances(xyz, edges):
    unique, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    rim = np.unique(unique[count == 1])
    i, j = unique.T
    lengths = np.linalg.norm(xyz[i] - xyz[j], axis=1)
    graph = coo_matrix((lengths, (i, j)), shape=(len(xyz), len(xyz))).tocsr()
    distance = dijkstra(graph + graph.T, indices=rim, min_only=True)
    assert np.isfinite(distance).all() and distance.max() > 0
    return distance


def poisson(mass, stiffness_matrix, interior, length):
    system = stiffness_matrix if length is None else stiffness_matrix * length**2 + diags(mass)
    solution = np.zeros_like(mass)
    solution[interior] = spsolve(system[interior][:, interior], mass[interior])
    if solution.min() < -1e-9:
        raise ArithmeticError("Negative Poisson solution")
    return np.sqrt(np.maximum(solution, 0))


def power_grid(u, w, count):
    s = u[:, None] * (count - 1)
    hats = np.maximum(1 - np.abs(s - np.arange(count)), 0)
    powers = (0.1, 0.15, 0.2, 0.25, 1 / 3, 0.5, 0.75, 1, 1.5)
    return [hats * w[:, None] ** exponent for exponent in powers]


def profiles(u, distance, mass, matrix):
    x = distance / distance.max()
    w = x**2 * (3 - 2 * x)
    hats = np.maximum(1 - np.abs(3 * u[:, None] - np.arange(4)), 0)
    assert np.allclose(hats.sum(axis=1), 1)
    yield "global-1", [w[:, None]]
    yield "global-4", [w[:, None] * hats]
    yield "quarter-4", [w[:, None] ** 0.25 * hats]
    yield "fit-4", power_grid(u, w, 4)
    yield "fit-8", power_grid(u, w, 8)
    yield "flat-4", [hats]
    for length in (None, 1, 3, 6):
        shape = poisson(mass, matrix, distance > 0, length)
        yield ("torsion" if length is None else f"screen-{length}"), [shape[:, None] * hats]


def partition(xyz, size):
    blocks = np.floor((xyz - xyz.min(axis=0)) / size).astype(int)
    _, group = np.unique(blocks, axis=0, return_inverse=True)
    order = np.random.default_rng(20261216).permutation(group.max() + 1)
    return (order % 5)[group.ravel()]


def fit(candidates, t, train):
    scale = np.sqrt(train)
    best = np.inf
    for features in candidates:
        params, error = nnls(features * scale[:, None], t * scale)
        if error < best:
            best = error
            fitted = features @ params
    return fitted


def predict(features, t, weights, folds, correction=None):
    prediction = np.zeros_like(t)
    for fold in range(5):
        train = weights * (folds != fold)
        base = fit(features, t, train)
        if correction is not None:
            residual = spsolve(diags(train) + correction, train * (t - base))
            base = np.maximum(0, base + residual)
        test = folds == fold
        prediction[test] = base[test]
    return prediction


def scores(prediction, target, weights):
    error = abs(prediction - target)
    order = np.argsort(error)
    ix = np.searchsorted(weights[order].cumsum(), weights.sum() * 0.95)
    bias = 100 * (weights @ (prediction - target)) / (weights @ target)
    return np.average(error, weights=weights), error[order[ix]], bias


def coverage(t, lo, hi, mass):
    hit = t > 0
    assert np.array_equal(hit, np.isfinite(lo) & np.isfinite(hi))
    clipped = hit & ((lo <= -REACH) | (hi >= REACH))
    split = hit & (hi - lo + STEP > t + 1e-8)
    gap = np.where(hit, np.maximum(0, np.maximum(lo, -hi) - STEP / 2), 0)
    missing = np.where(split, hi - lo + STEP - t, 0)
    valid = mass * ~clipped
    percentages = [np.average(flag, weights=mass) * 100 for flag in (~hit, clipped, split)]
    extras = [100 * (valid @ x) / (valid @ t) for x in (gap, missing)]
    print("area % miss/censored/split, excess % gap/void", np.round(percentages + extras, 3))
    return valid * ~split


def compare(xyz, u, t, mass, weights, edges, matrix):
    distance = distances(xyz, edges)
    models = dict(profiles(u, distance, mass, matrix))
    for size in (6, 12):
        folds = partition(xyz, size)
        print(f"{size} mm blocks: weighted MAE mm, p95 mm, proxy bias %")
        for key, features in models.items():
            values = predict(features, t, weights, folds)
            print(key, np.round(scores(values, t, weights), 3))
        for key in ("global-4", "fit-4", "screen-3"):
            values = predict(models[key], t, weights, folds, 3**2 * matrix)
            print(key + "+field", np.round(scores(values, t, weights), 3))


def run(path, name):
    print(name, hashlib.sha256(path.read_bytes()).hexdigest())
    with np.load(path, allow_pickle=False) as data:
        xyz, faces, u, t, lo, hi = (data[k] for k in ("V", "F", "u", "t", "lo", "hi"))
    mass, edges, half_cot = elements(xyz, faces)
    matrix = stiffness(edges, half_cot)
    assert np.allclose(matrix @ np.ones(len(mass)), 0)
    weights = coverage(t, lo, hi, mass)
    compare(xyz, u, t, mass, weights, edges, matrix)


if __name__ == "__main__":
    for code, label in CASES.items():
        run(Path(sys.argv[1]) / f"shape_FMA{code}.npz", label)
