"""Re-evaluate guided construction in an owned document and resource snapshot."""

from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

import numpy as np

from anthroforge.core import guide_support
from anthroforge.core.construction import Curve
from anthroforge.core.points import Point
from anthroforge.core.results import Port
from anthroforge.core.surfaces import Surface

from . import (
    candidate_outputs,
    guide_correspondence,
    guide_landmarks,
    guide_layer_edits,
    guided_knots,
    surface_evaluation,
    surface_results,
)
from .object_frames import Frames


class Construction:
    def __init__(self, engine, document, resources, mirror, cancel, traces):
        self.engine, self.document, self.mirror = engine, document, mirror
        self.resources = resources.snapshot()
        self.assets = self.resources.meshes
        self.cancel = SimpleNamespace(handle=cancel)
        self.hits = {}
        self.traces = traces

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

    def mapped_curve(self, curve):
        frame = Frames(self.engine, self.document).world(curve.id)
        inverse = np.linalg.inv(np.asarray(frame).reshape(4, 4))
        knots = [guided_knots.placed(p, self.mapped(p.guide), inverse) for p in curve.points]
        return replace(curve, points=tuple(knots))

    def curve(self, curve):
        frame = Frames(self.engine, self.document).world(curve.id)
        item = self.mapped_curve(curve)
        path = self.traces.evaluate(self, curve, item, frame)
        key = str(uuid4())
        self.resources.paths[key] = path
        self.install(replace(item, result=replace(item.result, asset=key)))

    def reflected(self, source):
        if hasattr(source, "rebound"):
            return source.rebound(tuple(map(self.mapped, source.hits())))
        for key in dict.fromkeys(use.curve for use in source.inputs):
            self.curve(self.document.object(key))
        interior = self.mapped(source.guide_interior) if source.guide_interior else None
        return replace(source, guide_interior=interior, flip=source.flip ^ bool(source.guide_boundaries))

    def surface(self, source):
        item = self.reflected(source)
        result = surface_evaluation.product(
            self.engine, self.document, self.resources, item, self.cancel.handle
        )
        key = str(uuid4())
        item = surface_results.register(self.assets, item, result, key, "mirrored guided footprint")
        self.install(surface_results.accepted(item, replace(item.result, asset=key)))

    def reflect_source(self, source):
        if isinstance(source, Point):
            hit = self.mapped(source.guide)
            from .point_evaluation import guide_anchor
            placed = guide_anchor(self.document, self.resources, replace(source, guide=hit), self.cancel.handle)
            self.install(placed)
        elif isinstance(source, Curve):
            self.curve(source)
        elif isinstance(source, Surface):
            self.surface(source)

    def build(self, item):
        source = self.document.object(item.source)
        self.reflect_source(source)
        if item.placement or item.neutral:
            from . import membrane_reflection
            item = membrane_reflection.transfer(self, item, source)
            self.install(item)
        if hits := guide_support.witnesses(item):
            self.install(guide_layer_edits.remap_corrections(item, map(self.mapped, hits)))
        for phase in ("base", "rest", "intrinsic", "final"):
            candidate_outputs.tissue(self, Port(item.id, phase))
        return self.document.object(item.id)
