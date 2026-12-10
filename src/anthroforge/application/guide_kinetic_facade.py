"""Correct the predicted guide from its immutable capture for the final geometry audit."""

import json
from typing import Any

import numpy as np

from anthroforge.native import construction, kinetic

from . import guide_attachment_motion as motion
from . import guide_bone_collisions as collisions
from . import guide_contact_surfaces as surfaces


def stable_positions(reference: Any, points: Any) -> Any:
    """Discard sub-nanounit solver noise before auditing the actual publication candidate."""
    span = np.max(np.ptp(reference, axis=0))
    grid = min(1e-9, np.ldexp(1.0, int(np.frexp(span)[1]) - 36))
    return reference + grid * np.rint((points - reference) / grid)


def stabilized(solver: kinetic.Facade, reference: Any, state: Any) -> Any:
    points = state[:solver.guides]
    snapped = stable_positions(reference, points)
    target = np.vstack((snapped, state[solver.guides:]))
    try:
        solver.step(state, target, verify=True)
    except kinetic.ContactRejection:
        return points
    return snapped


class GuideEndpoint:
    def __init__(self, request: Any, asset: Any, cancel: Any) -> None:
        self.request, self.asset, self.cancel = request, asset, cancel
        self.reference = surfaces.Surfaces.retained(asset.arrays)
        current = surfaces.Surfaces.capture(request)
        self.reference.require_domain(current)
        self.frame = motion.common(request, asset, json.loads(asset.metadata))
        self.inverse = np.linalg.inv(self.frame)
        self.current = motion.apply(self.inverse, current.points)


class KineticFacade(GuideEndpoint):
    def correct(self, mesh: Any) -> Any:
        sections = surfaces.unique_parts(self.reference, (self.reference.points, self.current))
        ids, faces = surfaces.geometry(mesh.array(3), mesh.counts[0], sections)
        solver = kinetic.Facade(mesh.counts[0], faces, mesh.counts[0] + len(ids), self.cancel)
        target = motion.apply(self.inverse, mesh.array(0))
        reference = self.asset.arrays["vertices"]
        start = np.vstack((reference, self.reference.points[ids]))
        end = np.vstack((target, self.current[ids]))
        try:
            points = stabilized(solver, reference, solver.replay(start, end))
        except kinetic.ContactRejection as error:
            raise collisions.rejection(self.request, self.reference, self.current, error) from error
        return construction.deformed(mesh, motion.apply(self.frame, points), self.request.cancel)
