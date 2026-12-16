"""Common boundary input and material validation for all creation tools."""

from collections import defaultdict
from dataclasses import dataclass
from itertools import batched, combinations

import numpy as np

from anthroforge.native import triangle_material


@dataclass(frozen=True)
class Boundary:
    checkpoint: str
    rows: tuple
    interior: tuple
    protected: frozenset
    clearance: float


def point(values):
    xyz = np.asarray(values, float)
    if xyz.shape != (3,) or not np.isfinite(xyz).all():
        raise ValueError("Use three finite coordinates per guide point.")
    return tuple(xyz.tolist())


def normalize(checkpoint, rows, interior, protected, clearance):
    loops = tuple(tuple(point(p) for p in row) for row in rows)
    if not loops or any(len(set(row)) < 3 for row in loops):
        raise ValueError("A boundary needs three distinct points per loop.")
    if protected is None:
        protected = (p for row in loops for p in row)
    return Boundary(checkpoint, loops, point(interior), frozenset(map(point, protected)), clearance)


def validate(mesh, guide):
    parents, weights = triangle_material.arrays(mesh)
    weights = weights.reshape(-1, 3, 3)
    count = mesh.counts[3]
    if len(parents) != count + 1 or len(weights) != count or parents[0] != guide.counts[3]:
        raise ValueError("The Membrane lost its checkpoint correspondence.")
    if np.any(parents[1:] < 0) or np.any(parents[1:] >= parents[0]):
        raise ValueError("Invalid checkpoint face.")
    valid = np.isfinite(weights).all() and np.min(weights) >= -1e-7
    if not valid or np.any(np.linalg.det(weights) <= 0):
        raise ValueError("The Membrane folds over its checkpoint. Adjust the boundary.")
    mapped = weights @ guide.array(0)[guide.array(3)[parents[1:]]]
    if not np.allclose(mapped, mesh.array(0)[mesh.array(3)], rtol=0, atol=1e-7):
        raise ValueError("The Membrane leaves its checkpoint.")
    require_unique(parents[1:], weights)


def disjoint(previews):
    records = [triangle_material.arrays(p.mesh) for p in previews]
    parents = np.concatenate([ids[1:] for ids, _ in records])
    weights = np.concatenate([w.reshape(-1, 3, 3) for _, w in records])
    require_unique(parents, weights)


def require_unique(parents, weights):
    by_face = defaultdict(list)
    for i, face in enumerate(parents):
        by_face[face].append(i)
    pairs = (pair for ids in by_face.values() for pair in combinations(ids, 2))
    for group in batched(pairs, 4096):
        a, b = weights[np.array(group).T, :, :2]
        sides = np.concatenate([a - np.roll(a, 1, axis=1), b - np.roll(b, 1, axis=1)], axis=1)
        axes = sides[:, :, [1, 0]] * [-1, 1]
        axes /= np.maximum(np.linalg.norm(axes, axis=2, keepdims=True), 1e-30)
        va, vb = axes @ a.transpose(0, 2, 1), axes @ b.transpose(0, 2, 1)
        depth = np.minimum(va.max(2), vb.max(2)) - np.maximum(va.min(2), vb.min(2))
        if np.any(depth.min(1) > 1e-9):
            raise ValueError("Overlapping checkpoint contacts. Adjust the boundary.")
