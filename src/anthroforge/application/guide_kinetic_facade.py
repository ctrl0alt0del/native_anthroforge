"""Correct the predicted guide from its immutable capture for the final geometry audit."""

import json
from typing import Any

import numpy as np

from anthroforge.native import construction, kinetic

from . import guide_attachment_motion as motion
from . import guide_bone_collisions as collisions
from . import guide_bone_following as following
from . import guide_contact_surfaces as surfaces


def grid(reference: Any) -> float:
    """The position noise floor: a power of two about 2^-36 of the span, at most a nanometre."""
    span = np.max(np.ptp(reference, axis=0))
    return float(min(1e-9, np.ldexp(1.0, int(np.frexp(span)[1]) - 36)))


def stable_positions(reference: Any, points: Any) -> Any:
    """Discard sub-nanounit solver noise before auditing the actual publication candidate."""
    step = grid(reference)
    return reference + step * np.rint((points - reference) / step)


def unmoved(reference: Any, points: Any) -> Any:
    """Points within half a noise step of their capture position return to it exactly. Re-evaluating
    untouched bones and guide frames leaves roundoff below 1e-12 m on most points, and the contact
    search treats any change as motion, so without this a local edit replays the whole skeleton
    (milestone 4: 28k of 37k guide vertices, facade 1.6-5.2 s)."""
    still = np.all(np.abs(points - reference) < 0.5 * grid(reference), axis=1)
    return np.where(still[:, None], reference, points)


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
    def predict(self, mesh: Any) -> Any:
        """The transported guide moved so each point follows the bone surface it wraps."""
        sections = list(self.reference.slices())
        parts = [part for part, _ in sections[::2]]  # One raw contact surface per capture source.
        guide = self.asset.arrays["vertices"]
        allowed = following.contributors(self.asset.arrays, len(guide), len(parts))
        work = self.request.transport
        points = following.followed(guide, self.reference.points, self.current, parts, allowed,
                                    work.plans if work else None)
        return construction.deformed(mesh, motion.apply(self.frame, points), self.request.cancel)

    def correct(self, mesh: Any) -> Any:
        sections = surfaces.unique_parts(self.reference, (self.reference.points, self.current))
        ids, faces = surfaces.geometry(mesh.array(3), mesh.counts[0], sections)
        solver = kinetic.Facade(mesh.counts[0], faces, mesh.counts[0] + len(ids), self.cancel)
        target = motion.apply(self.inverse, mesh.array(0))
        reference = self.asset.arrays["vertices"]
        start = np.vstack((reference, self.reference.points[ids]))
        end = unmoved(start, np.vstack((target, self.current[ids])))
        try:
            points = stabilized(solver, reference, solver.replay(start, end))
        except kinetic.ContactRejection as error:
            raise collisions.rejection(self.request, self.reference, self.current, error) from error
        return construction.deformed(mesh, motion.apply(self.frame, points), self.request.cancel)
