"""Direct Membrane authoring edits and neutral-profile evaluation."""

from dataclasses import replace

import numpy as np

from anthroforge.core.membrane_shape import Band, Morphology, NeutralProfile

from . import (
    membrane_definition,
    membrane_elevation,
    membrane_geometry,
    membrane_preparation,
    object_operations,
    tissue_operations,
)


def install(session, item, **changes):
    updated = replace(item, **changes)
    tissue_operations.require_transition(session.document, item, updated)
    object_operations.install(session, updated)


def current(session, target):
    item = tissue_operations.tissue(session, target)
    if item.base_result.status != "ready":
        raise ValueError("Wait for a current Tissue base.")
    ctx = membrane_preparation.prepare(session.document, session.resources, item, 0)
    key = membrane_elevation.binding(session.document, ctx.source, ctx.base)
    return item, ctx, key


def place(session, target, vectors=None, directions=None):
    item, ctx, key = current(session, target)
    if vectors is None:
        return install(session, item, placement=None)
    xyz, faces = ctx.sheet.array(0), ctx.sheet.array(3)
    rays = None if directions is None else np.asarray(directions, dtype=float)
    if rays is not None and rays.shape != xyz.shape:
        raise ValueError("Use one inflation direction per vertex.")
    delta = np.asarray(vectors, dtype=float) / 1000
    placement = membrane_elevation.encode(key, xyz, faces, delta, rays)
    install(session, item, placement=placement)


def capture(session, target, thickness_mm, station):
    item, ctx, key = current(session, target)
    if len(thickness_mm) != ctx.base.counts[0]:
        raise ValueError("Neutral profile does not match the footprint.")
    law = item.parts[0].a.inflation
    values = tuple(float(x)/1000 for x in thickness_mm)
    profile = NeutralProfile(key, law.mode, law.amount, values, tuple(station))
    install(session, item, neutral=profile)


def customize(session, target, changes):
    item = tissue_operations.tissue(session, target)
    values = dict(changes)
    if values.keys() - Morphology.__dataclass_fields__.keys():
        raise ValueError("Unknown Tissue morphology setting.")
    if "bands" in values:
        values["bands"] = tuple(Band(**row) for row in values["bands"])
    install(session, item, morphology=replace(item.morphology, **values))


def dimensions(shape, station):
    x = 2 * station - 1
    belly = (1 - x*x).clip(0, 1)
    profile = shape.fullness*belly + shape.peak*x + (shape.length-1)*4*belly*(1-belly)
    local = np.zeros_like(station)
    for band in shape.bands:
        local += band.strength * np.exp(-.5*((station-band.center)/band.width)**2)
    if np.max(abs(local)) > 1.5:
        raise ValueError("Bands overlap too strongly. Reduce their width or strength.")
    return shape.gain * np.exp(profile + local)


def directions(ctx, item):
    placement = item.placement
    if placement and placement.rays:
        xyz, faces = ctx.sheet.array(0), ctx.sheet.array(3)
        basis, _ = membrane_elevation.frames(xyz, faces, placement.faces)
        return np.einsum("ijk,ik->ij", basis, placement.rays)
    return membrane_geometry.normals(ctx.base) * (-1 if item.reverse else 1)


def heights(ctx, item, neutral):
    shape = item.morphology
    if shape == Morphology():
        return neutral
    u = np.asarray(item.neutral.station) if item.neutral else ctx.stations
    return neutral * dimensions(shape, u)


def define(ctx, item, original, height):
    if not item.morphology.definition or not height.any():
        return height
    fit = dict(b=ctx.base.array(0), f=ctx.base.array(3), direction=directions(ctx, item))
    contrast, mask = membrane_definition.relief(fit, original, ctx)
    law = membrane_definition.Definition(fit, contrast, mask)
    return law.apply(height, item.morphology.definition)


def baseline(doc, ctx, item):
    profile = item.neutral
    if profile is None:
        return None
    if profile.binding != membrane_elevation.binding(doc, ctx.source, ctx.base):
        raise ValueError("Rebind neutral thickness to the current footprint.")
    law = item.parts[0].a.inflation
    if law.mode != profile.law or len(profile.thickness) != ctx.base.counts[0]:
        raise ValueError("The neutral profile needs its original model and footprint.")
    return np.asarray(profile.thickness) * (law.amount / profile.amount)
