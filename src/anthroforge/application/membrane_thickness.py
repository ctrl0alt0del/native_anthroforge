"""Capture and resolve signed thickness strokes on a guide-bound sheet."""

from dataclasses import replace

import numpy as np
from scipy.sparse.csgraph import dijkstra

from anthroforge.core.membranes import DirectMembrane
from anthroforge.core.tissue_settings import Correction

from . import guide_landmarks, membrane_directions, tissue_operations
from .membrane_preparation import prepare


def footprint(ctx, xyz):
    points = np.asarray(xyz)
    closest, corners, weights = membrane_directions.projected(ctx.sheet, points, ctx.cancel)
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
    xyz = [ctx.resolve_stroke(s) for s in strokes]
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


def paint(
    session, target, side="a", amount_mm=0, radius_mm=0, indices=(), positions=(), erase=False
):
    item = tissue_operations.tissue(session, target)
    source = session.document.object(item.source)
    enabled = ("a", "b") if item.both_sides else ("a",)
    if not isinstance(source, DirectMembrane) or side not in enabled:
        raise ValueError("Choose an enabled side of a direct Membrane Tissue.")
    amount = 0 if erase else amount_mm
    strokes = samples(session, item, source, indices, positions, amount, radius_mm)
    if strokes:
        install_strokes(session, item, side, strokes)


def install_strokes(session, item, side, strokes):
    original = getattr(item.parts[0], side)
    changed = replace(original, corrections=original.corrections + strokes)
    part = replace(item.parts[0], **{side: changed})
    tissue_operations.install_inflation(session, item, replace(item, parts=(part,)))


def samples(session, item, source, indices, positions, amount, radius):
    ctx = prepare(session.document, session.resources, item, 0)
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
