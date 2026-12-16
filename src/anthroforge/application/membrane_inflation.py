"""Normal shells and longitudinal profiles over the same directly authored sheet."""

from dataclasses import dataclass, replace

import numpy as np
from scipy.sparse.csgraph import dijkstra

from anthroforge.core.membranes import DirectMembrane
from anthroforge.core.tissue_settings import Correction
from anthroforge.native import construction, tissue_shapes

from . import (
    guide_correspondence,
    guide_landmarks,
    membrane_directions,
    membrane_field,
    membrane_geometry,
    tissue_operations,
)
from .tissue_output import TissueOutput


@dataclass(frozen=True)
class Context:
    base: object
    sheet: object
    links: object
    stage: object
    resources: object
    cancel: int
    progress: object


def require_arrows(source):
    if not isinstance(source, DirectMembrane) or not source.arrows or any(a.broken for a in source.arrows):
        raise ValueError("Provide valid Membrane directions for longitudinal inflation.")


def context(doc, resources, item, cancel):
    source = membrane_geometry.current(doc, resources, doc.object(item.source), cancel)
    base = resources.meshes[item.base_result.asset].mesh
    guide, sheet = membrane_field.sheet(doc, resources, source, base, cancel)
    links = membrane_field.graph(sheet)
    progress = None
    sides = (item.parts[0].a, item.parts[0].b) if item.both_sides else (item.parts[0].a,)
    if any(s.inflation.enabled and s.inflation.mode == "LONGITUDINAL" for s in sides):
        require_arrows(source)
        paths = membrane_field.samples(guide, source, cancel)
        progress = membrane_field.longitudinal(links, sheet, paths, cancel)
    stage = doc.guiding_surface.layer(source.support_layer).stage
    return Context(base, sheet, links, stage, resources, cancel, progress)


def evaluate(doc, resources, item, cancel):
    ctx = context(doc, resources, item, cancel)
    part = item.parts[0]
    shell = tissue_shapes.normal(ctx.base, envelope(part.a.inflation), (), item.reverse, cancel)
    normal = membrane_geometry.normals(ctx.base) * (-1 if item.reverse else 1)
    a = height(ctx, part.a, shell)
    b = height(ctx, part.b) if item.both_sides else np.zeros_like(a)
    field = next((f.values for f in item.fields if f.name == "INFLATION"), ())
    if field:
        a += np.asarray(field) * part.a.inflation.amount
    xyz = ctx.base.array(0)
    points = np.vstack((xyz + normal*a[:, None], xyz - normal*b[:, None]))
    return TissueOutput(mesh=construction.deformed(shell, points, cancel), diagnostics=())


def envelope(settings):
    if settings.mode == "LONGITUDINAL":
        return replace(settings, amount=1., minimum=0.)
    return settings


def height(ctx, side, shell=None):
    settings = side.inflation
    xyz = ctx.base.array(0)
    if not settings.enabled:
        return np.zeros(len(xyz))
    shell = shell or tissue_shapes.normal(ctx.base, envelope(settings), (), False, ctx.cancel)
    values = np.linalg.norm(shell.array(0)[:len(xyz)] - xyz, axis=1)
    if settings.mode == "LONGITUDINAL":
        profile = np.interp(ctx.progress, np.linspace(0, 1, 4), settings.profile.depths)
        values *= profile
    smoothed = membrane_field.smooth(ctx.links, values, side.smoothing)
    return np.maximum(settings.minimum, smoothed + corrections(ctx, side.corrections))


def footprint(ctx, xyz):
    closest, corners, weights = membrane_directions.projected(ctx.sheet, np.asarray(xyz), ctx.cancel)
    starts = corners[np.arange(len(xyz)), weights.argmax(axis=1)]
    return starts, np.linalg.norm(closest - xyz, axis=1)


def brush_groups(strokes):
    first = 0
    for index, stroke in enumerate(strokes):
        if index and not stroke.continuation:
            yield slice(first, index)
            first = index
    yield slice(first, len(strokes))


def corrections(ctx, strokes):
    values = np.zeros(ctx.links.shape[0])
    if not strokes:
        return values
    xyz = [guide_correspondence.resolve(ctx.stage, ctx.resources, s.hit, ctx.cancel).position for s in strokes]
    starts, gaps = footprint(ctx, xyz)
    for group in brush_groups(strokes):
        stroke = strokes[group.start]
        radius = stroke.radius_mm / 1000
        centers = starts[group][gaps[group] <= max(1e-7, radius)]
        if len(centers):
            distance = dijkstra(ctx.links, indices=np.unique(centers), min_only=True, limit=radius)
            weight = np.maximum(1 - distance / max(1e-12, radius), 0.)
            values = np.where(weight > 0, stroke.amount_mm / 1000 * weight, values)
    return values


def paint(session, target, side="a", amount_mm=0, radius_mm=0, indices=(), positions=(), erase=False):
    item = tissue_operations.tissue(session, target)
    source = session.document.object(item.source)
    if not isinstance(source, DirectMembrane) or side not in ("a", "b") or (side == "b" and not item.both_sides):
        raise ValueError("Choose an enabled side of a direct Membrane Tissue.")
    strokes = samples(session, item, source, indices, positions, 0 if erase else amount_mm, radius_mm)
    if not strokes:
        return
    original = getattr(item.parts[0], side)
    changed = replace(original, corrections=original.corrections+strokes)
    part = replace(item.parts[0], **{side: changed})
    tissue_operations.install_inflation(session, item, replace(item, parts=(part,)))


def samples(session, item, source, indices, positions, amount, radius):
    ctx = context(session.document, session.resources, item, 0)
    if any(i < 0 or i >= ctx.links.shape[0] for i in indices):
        raise ValueError("Choose current Base vertices.")
    xyz = [*ctx.sheet.array(0)[list(indices)], *positions]
    if not xyz:
        return ()
    hits = guide_landmarks.author_snap(session, xyz, source.support_layer)
    candidates = [Correction(h, amount, radius) for h in hits]
    _, gaps = footprint(ctx, [h.position for h in hits])
    kept = [c for c, gap in zip(candidates, gaps, strict=True) if gap <= max(1e-7, radius / 1000)]
    return tuple(replace(c, continuation=i > 0) for i, c in enumerate(kept))
