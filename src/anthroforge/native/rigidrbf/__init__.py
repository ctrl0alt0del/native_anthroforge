"""Indexed, neutral-reference skeletal deformation. One worker owns a binding at a time."""

from collections import OrderedDict
from dataclasses import dataclass

import numpy as np
from igl.predicates import find_intersections

from .binding import Mesh, bind, freeze, positions, require
from .patch import Patch, expand

__all__ = ["Mesh", "RigidRBF"]


def hits(points, faces, obstacles):
    if not obstacles:
        return np.empty(0, dtype=np.int64)
    offsets = np.cumsum([0, *(len(m.points) for m in obstacles)])
    triangles = np.vstack([m.faces + offsets[i] for i, m in enumerate(obstacles)])
    vertices = np.vstack([m.points for m in obstacles])
    _, pairs, _ = find_intersections(points, faces, vertices, triangles.astype(np.int64))
    return np.unique(pairs[:, 0]) if len(pairs) else np.empty(0, dtype=np.int64)


def check():
    pass


@dataclass(frozen=True)
class Proposal:
    points: np.ndarray
    active: np.ndarray
    patch: object = None
    rotation: object = None


class RigidRBF:
    def __init__(self, target, sources, meters_per_unit=1.0, regions=None, cancel=check):
        require(bool(sources) and meters_per_unit > 0, "Missing driver or invalid scale")
        self.units = meters_per_unit
        self.original = np.array(target.points, dtype=float, copy=True)
        self.target = freeze(target, self.units)
        self.keys = tuple(sorted(sources))
        self.sources = tuple(freeze(sources[k], self.units) for k in self.keys)
        self.radius = 0.035
        self.weights = bind(self.target, self.sources, self.radius, cancel)
        self.regions = self.region_indices(regions or {})
        self.plans = OrderedDict()

    def region_indices(self, regions):
        inverse = self.weights.tocsc()
        unweighted = np.flatnonzero(np.diff(inverse.indptr) == 0)
        self.unsupported = tuple(self.keys[i] for i in unweighted)
        rows = []
        for i, key in enumerate(self.keys):
            selected = regions.get(key)
            if selected is None or not np.any(selected):
                rows.append(inverse.indices[slice(*inverse.indptr[i : i + 2])].copy())
            else:
                require(selected.shape == (len(self.original),), "Invalid contributor mask")
                rows.append(np.flatnonzero(selected))
        return tuple(rows)

    def active(self, current, changed, obstacles):
        mask = np.zeros(len(self.original), dtype=bool)
        for j, mesh in enumerate(self.sources):
            if self.keys[j] in changed or np.abs(current[j] - mesh.points).max() > 1e-12:
                mask[self.regions[j]] = True
        touched = hits(self.original, self.target.faces, obstacles)
        mask[self.target.faces[touched].ravel()] = True
        for _ in range(3):
            mask = expand(mask, self.target.faces)
        return mask

    def propose(self, drivers, changed=(), obstacles=(), cancel=check):
        require(set(self.keys) == set(drivers), "Source membership changed")
        pairs = zip(self.keys, self.sources, strict=True)
        posed = [positions(s, drivers[k], self.units) for k, s in pairs]
        cancel()
        active = self.active(posed, changed, obstacles)
        output = self.original.copy()
        if not active.any():
            return Proposal(output, active)
        patch = self.patch(active)
        points, rotation = patch.solve(self.sources, posed, self.radius, cancel)
        output[active] = points[active] / self.units
        require(np.isfinite(output).all(), "Invalid deformation")
        return Proposal(output, active, patch, rotation)

    def correct(self, proposal, obstacles):
        patch = proposal.patch
        require(patch is not None, "No active region for contact correction")
        indices = hits(proposal.points, patch.faces, obstacles)
        require(indices.size, "No active contact witness for correction")
        points = proposal.points.copy()
        points[patch.rows] += patch.lift(self.target, proposal.rotation, indices) / self.units
        require(np.isfinite(points).all(), "Invalid contact correction")
        require(not np.array_equal(points, proposal.points), "No contact correction progress")
        return Proposal(points, proposal.active, patch, proposal.rotation)

    def patch(self, mask):
        code = np.packbits(mask).tobytes()
        if code not in self.plans:
            self.plans[code] = Patch(self.target, self.weights, mask)
            if len(self.plans) > 8:
                self.plans.popitem(last=False)
        self.plans.move_to_end(code)
        return self.plans[code]

    def size(self):
        meshes = (self.target, *self.sources)
        static = sum(m.points.nbytes + m.faces.nbytes for m in meshes) + self.original.nbytes
        regions = sum(indices.nbytes for indices in self.regions)
        return static + regions + self.weights.nnz * 16 + sum(p.size() for p in self.plans.values())
