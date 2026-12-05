"""Persist each physical counterpart's material trace with its accepted raised guide."""

import numpy as np

from anthroforge.core import guide_support

from . import fiber_trace, geodesic_evaluation, guide_fibers, guide_landmarks, vcp_mirror_assets
from .path_assets import PathAsset


def prefix(identity):
    return "mirrorTrace_" + vcp_mirror_assets.key(identity.owner, identity.instance) + "_"


def retained(arrays, identity):
    tag = prefix(identity)
    return {k: arrays[k] for k in arrays if k.startswith(tag)}


class Store:
    def __init__(self, doc, resources, identity):
        layer = guide_support.support(doc, doc.object(identity.owner))
        stage = doc.guiding_surface.layers[doc.guiding_surface.index(layer) + 1].stage
        previous = resources.skin.get(stage.data)
        self.prefix = prefix(identity)
        self.previous = retained(previous.arrays, identity) if previous else {}
        self.written = {}

    def evaluate(self, ctx, source, item, frame):
        generation = guide_fibers.generation(ctx.document, source)
        shape = (generation, ctx.mirror.frame, frame, guide_fibers.authored_shape(source))
        tag = self.prefix + vcp_mirror_assets.key(repr(shape), source.id) + "_"
        key, mesh = guide_landmarks.mesh(ctx.document, ctx.resources, guide_support.identity(source))
        if tag + "records" in self.previous:
            return self.publish(ctx, item, frame, key, mesh, generation, tag)
        path = geodesic_evaluation.evaluate(ctx.engine, ctx.document, ctx.resources, item, ctx.cancel.handle)
        asset = guide_fibers.capture(ctx.document, mesh, key, item, path, frame, ctx.cancel.handle)
        self.remember(tag, asset)
        return asset

    def remember(self, tag, asset):
        trace = asset.capture
        self.written[tag + "domain"] = np.frombuffer(trace.domain.encode("ascii"), dtype=np.uint8)
        self.written[tag + "faces"] = asset.guide_faces
        for name in ("records", "normal", "tangent", "parameters"):
            self.written[tag + name] = getattr(trace, name)

    def publish(self, ctx, item, frame, key, mesh, generation, tag):
        arrays = self.previous
        domain = bytes(arrays[tag + "domain"]).decode("ascii")
        trace = fiber_trace.Trace(generation, domain, *(arrays[tag + name] for name in
                                 ("records", "normal", "tangent", "parameters")))
        prior = PathAsset(None, item, guide_faces=arrays[tag + "faces"])
        asset = guide_fibers.publish(mesh, key, item, prior, trace, frame, ctx.cancel.handle)
        self.remember(tag, asset)
        return asset
