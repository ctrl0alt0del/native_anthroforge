"""Re-evaluate guided construction in an owned document and resource snapshot."""

from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

import numpy as np

from anthroforge.core.construction import Curve
from anthroforge.core.points import Point
from anthroforge.core.results import Port
from anthroforge.core.surfaces import Surface

from . import (
    candidate_outputs,
    geodesic_evaluation,
    guide_correspondence,
    guide_landmarks,
    guided_knots,
    surface_evaluation,
    surface_results,
)
from .object_frames import Frames


class Construction:
    def __init__(self, engine, document, resources, mirror, cancel):
        self.engine, self.document, self.mirror = engine, document, mirror
        self.resources = resources.snapshot()
        self.assets = self.resources.meshes
        self.cancel = SimpleNamespace(handle=cancel)
        self.hits = {}

    def install(self, item):
        objects = tuple(item if obj.id == item.id else obj for obj in self.document.objects)
        self.document = replace(self.document, objects=objects)

    def mapped(self, hit):
        if hit not in self.hits:
            stage = self.document.guiding_surface.layer(hit.layer).stage
            current = guide_correspondence.resolve(stage, self.resources, hit, self.cancel.handle)
            position = self.engine.world_point(self.mirror.frame, current.position)
            (self.hits[hit],) = guide_landmarks.snap(
                self.document, self.resources, [position], self.cancel.handle, hit.layer
            )
        return self.hits[hit]

    def curve(self, curve):
        frame = Frames(self.engine, self.document).world(curve.id)
        inverse = np.linalg.inv(np.asarray(frame).reshape(4, 4))
        knots = [guided_knots.placed(p, self.mapped(p.guide), inverse) for p in curve.points]
        item = replace(curve, points=tuple(knots))
        path = geodesic_evaluation.evaluate(
            self.engine, self.document, self.resources, item, self.cancel.handle
        )
        key = str(uuid4())
        self.resources.paths[key] = path
        self.install(replace(item, result=replace(item.result, asset=key)))

    def surface(self, source):
        for key in dict.fromkeys(use.curve for use in (*source.curves, *source.guide_boundaries)):
            self.curve(self.document.object(key))
        interior = self.mapped(source.guide_interior)
        # Reflection reverses the winding of charts rebuilt from the ordered rails.
        item = replace(
            source, guide_interior=interior, flip=source.flip ^ bool(source.guide_boundaries)
        )
        result = surface_evaluation.product(
            self.engine, self.document, self.resources, item, self.cancel.handle
        )
        key = str(uuid4())
        item = surface_results.register(self.assets, item, result, key, "mirrored guided footprint")
        self.install(surface_results.accepted(item, replace(item.result, asset=key)))

    def build(self, item):
        source = self.document.object(item.source)
        if isinstance(source, Point):
            hit = self.mapped(source.guide)
            self.install(replace(source, guide=hit))
        elif isinstance(source, Curve):
            self.curve(source)
        elif isinstance(source, Surface):
            self.surface(source)
        for phase in ("base", "rest", "intrinsic", "final"):
            candidate_outputs.tissue(self, Port(item.id, phase))
        return self.document.object(item.id)
