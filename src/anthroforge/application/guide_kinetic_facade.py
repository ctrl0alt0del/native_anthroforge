"""Receive a guide prediction, correct it from capture, then certify the publication path."""

import json
from typing import Any

import numpy as np

from anthroforge.native import construction, kinetic

from . import guide_attachment_motion as motion
from . import guide_contact_surfaces as surfaces


def stable_positions(reference: Any, points: Any) -> Any:
    """Discard sub-nanounit solver noise before auditing the actual publication candidate."""
    span = np.max(np.ptp(reference, axis=0))
    grid = min(1e-9, np.ldexp(1.0, int(np.frexp(span)[1]) - 36))
    return reference + grid * np.rint((points - reference) / grid)


class Replay:
    def __init__(self, mesh: Any, reference: surfaces.Surfaces, a: Any, b: Any,
                 cancel: Any) -> None:
        sections = surfaces.unique_parts(reference, (a, b))
        self.ids, faces = surfaces.geometry(mesh.array(3), mesh.counts[0], sections)
        self.facade = kinetic.Facade(mesh.counts[0], faces, mesh.counts[0] + len(self.ids), cancel)
        self.before, self.after = a[self.ids], b[self.ids]

    def corrected(self, start: Any, target: Any) -> Any:
        state = self.facade.replay(np.vstack((start, self.before)), np.vstack((target, self.after)))
        return state[:len(start)]

    def verify(self, start: Any, target: Any) -> None:
        self.facade.step(np.vstack((start, self.before)), np.vstack((target, self.after)), True)


class KineticFacade:
    def __init__(self, request: Any, asset: Any, cancel: Any) -> None:
        self.request, self.asset, self.cancel = request, asset, cancel
        self.reference = surfaces.Surfaces.retained(asset.arrays)
        current = surfaces.Surfaces.capture(request)
        self.reference.require_domain(current)
        self.frame = motion.common(request, asset, json.loads(asset.metadata))
        self.inverse = np.linalg.inv(self.frame)
        self.current = motion.apply(self.inverse, current.points)

    def correct(self, mesh: Any) -> Any:
        replay = Replay(mesh, self.reference, self.reference.points, self.current, self.cancel)
        target = motion.apply(self.inverse, mesh.array(0))
        reference = self.asset.arrays["vertices"]
        points = stable_positions(reference, replay.corrected(reference, target))
        return construction.deformed(mesh, motion.apply(self.frame, points), self.request.cancel)

    def verify(self, mesh: Any, previous: Any) -> None:
        stage = self.request.document.guiding_surface.layers[0].stage
        accepted = self.request.resources.meshes[stage.asset].mesh
        latest = previous.arrays.get("contact_latest", self.reference.points)
        frame = json.loads(previous.metadata).get("contact_frame", np.eye(4))
        start = motion.apply(np.linalg.inv(frame), accepted.array(0))
        replay = Replay(mesh, self.reference, latest, self.current, self.cancel)
        replay.verify(start, motion.apply(self.inverse, mesh.array(0)))
