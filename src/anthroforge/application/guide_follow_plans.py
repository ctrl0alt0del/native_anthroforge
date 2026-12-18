"""Compact reference queries and the last weighted contribution of each bone.

A worker takes exclusive ownership of a plan during evaluation. A concurrent
miss computes the same result independently. No mesh or scene is retained.
"""

from dataclasses import dataclass
from hashlib import sha256
from threading import Lock
from typing import Any

import numpy as np

from . import guide_bone_following as follow


def digest(*arrays):
    h = sha256()
    for a in arrays:
        h.update(repr((a.dtype.str, a.shape)).encode())
        h.update(np.ascontiguousarray(a).data)
    return h.digest()


def identity(guide, reference, parts, allowed):
    params = (tuple(parts), follow.BLEND, follow.NEIGHBOURS, follow.RIDGE)
    return digest(guide, reference, allowed), repr(params)


def ranges(guide, trees):
    from scipy.spatial import cKDTree

    points = np.vstack([tree.data for tree in trees])
    nearest = cKDTree(points).query(guide)[0]
    magnitude = max(1.0, np.abs(points).max(), np.abs(guide).max())
    # The globally nearest source is either allowed or closer than every
    # allowed source. No part farther than the blend cutoff can affect it.
    reach = nearest + 3 * follow.BLEND + 128 * np.finfo(float).eps * magnitude
    return guide - reach[:, None], guide + reach[:, None]


def distances(guide, trees):
    lo, hi = ranges(guide, trees)
    result = np.full((len(guide), len(trees)), np.inf)
    for i, tree in enumerate(trees):
        hits = np.ones(len(guide), dtype=bool)
        for axis in range(3):
            hits &= (lo[:, axis] <= tree.maxes[axis]) & (hi[:, axis] >= tree.mins[axis])
        result[hits, i] = tree.query(guide[hits])[0]
    return result


def weights(d, allowed):
    owner = np.where(allowed, d, np.inf).min(1, keepdims=True)
    eligible = np.where(allowed | (d < owner), d, np.inf)
    excess = eligible - eligible.min(1, keepdims=True)
    valid = excess < 3 * follow.BLEND
    blend = np.exp(-((np.where(valid, excess, np.inf) / follow.BLEND) ** 2))
    return blend / blend.sum(1, keepdims=True)


@dataclass
class Contribution:
    rows: Any
    neighbours: Any
    weight: Any
    key: bytes = b""
    value: Any = None

    def evaluate(self, guide, reference, current):
        key = digest(current)
        if key != self.key:
            points = follow.affine(guide[self.rows], reference, current, self.neighbours)
            self.value = points * self.weight
            self.key = key
        return self.value

    def size(self):
        return sum(a.nbytes for a in (self.rows, self.neighbours, self.weight, self.value))


def prepare(guide, reference, parts, allowed):
    from scipy.spatial import cKDTree

    trees = [cKDTree(reference[part]) for part in parts]
    blend = weights(distances(guide, trees), allowed)
    dtype = np.int32 if max(len(guide), len(reference)) < 2**31 else np.int64
    plan = {}
    for i, tree in enumerate(trees):
        rows = np.flatnonzero(blend[:, i]).astype(dtype)
        if len(rows):
            k = min(follow.NEIGHBOURS, tree.n)
            near = tree.query(guide[rows], k=k)[1].reshape(len(rows), k)
            plan[i] = Contribution(rows, near.astype(dtype), blend[rows, i, None])
    return plan


class Plans:
    def __init__(self, limit=64 * 1024**2):
        self.limit = limit
        self.entries = {}
        self.lock = Lock()

    def retain(self, key, plan):
        size = sum(c.size() for c in plan.values())
        if size > self.limit:
            return
        with self.lock:
            self.entries.pop(key, None)
            while self.entries and size + sum(n for n, _ in self.entries.values()) > self.limit:
                self.entries.pop(next(iter(self.entries)))
            self.entries[key] = size, plan

    def predict(self, guide, reference, current, parts, allowed):
        key = identity(guide, reference, parts, allowed)
        with self.lock:
            _, plan = self.entries.pop(key, (0, None))
        if plan is None:
            plan = prepare(guide, reference, parts, allowed)
        result = np.zeros_like(guide, dtype=np.float64)
        for i, contribution in plan.items():
            part = parts[i]
            value = contribution.evaluate(guide, reference[part], current[part])
            result[contribution.rows] += value
        self.retain(key, plan)
        return result


@dataclass(frozen=True)
class Transport:
    plans: Plans
    fit_only: bool = False
    bindings: Any = None
