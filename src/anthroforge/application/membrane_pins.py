"""Guide-bound relative corrections between height smoothing and thickness paint."""

from collections import defaultdict
from dataclasses import replace

import numpy as np

from anthroforge.core.tissue_settings import FieldPin
from anthroforge.native import membrane_pins

from . import guide_correspondence, guide_landmarks, membrane_directions, membrane_edits
from .membrane_preparation import prepare


def project(ctx, positions, numbered=True):
    xyz = np.asarray(positions)
    points, corners, weights = membrane_directions.projected(ctx.sheet, xyz, ctx.cancel)
    free = np.ones(ctx.base.counts[0], dtype=bool)
    free[ctx.rim] = False
    outside = np.linalg.norm(points - xyz, axis=1) > 1e-6
    rim = (free[corners] * weights).sum(axis=1) <= 1e-7
    if np.any(outside | rim):
        index = np.flatnonzero(outside | rim)[0] + 1
        name = f"field pin {index}" if numbered else "the field pin"
        raise ValueError(f"Place {name} inside the Membrane, away from its rim.")
    return free, corners, weights


def adjust(ctx, heights, side):
    if not side.pins:
        return heights
    ctx.check_cancelled()
    positions = [ctx.resolve_landmark(p) for p in side.pins]
    free, corners, weights = project(ctx, positions)
    groups = defaultdict(list)
    for pin, ids, load in zip(side.pins, corners, weights, strict=True):
        if pin.lift_percent:
            groups[pin.spread_mm / 1000].append((ids, load, pin.lift_percent / 100))
    if not groups:
        return heights
    change = membrane_pins.relative_change(ctx.operators, free, groups, ctx.check_cancelled)
    return heights + (heights - side.inflation.minimum) * change


def positions(session, item, side):
    layer = session.document.object(item.source).support_layer
    stage = session.document.guiding_surface.layer(layer).stage
    pins = getattr(item.parts[0], side).pins
    return [(p.id, guide_correspondence.resolve(stage, session.resources, p.hit).position)
            for p in pins]


def place(session, item, position):
    ctx = prepare(session.document, session.resources, item, 0)
    hit, = guide_landmarks.author_snap(session, [position], ctx.source.support_layer)
    project(ctx, [hit.position], numbered=False)
    return hit


def changed(pins, action, key, hit, changes):
    if set(changes) - {"spread_mm", "lift_percent"}:
        raise ValueError("Only pin lift and spread are editable.")
    if action == "add" and hit and not key:
        return (*pins, FieldPin(hit, **changes))
    pin = next((p for p in pins if p.id == key), None)
    if pin is None:
        raise ValueError("Choose an existing field pin.")
    if action == "remove" and not (hit or changes):
        return tuple(p for p in pins if p != pin)
    if action != "update" or not (hit or changes):
        raise ValueError("Choose a valid field pin action.")
    updated = replace(pin, hit=hit or pin.hit, **changes)
    return tuple(updated if p == pin else p for p in pins)


def edit(session, target, action, side="a", key="", position=None, changes=None):
    item, _, original = membrane_edits.editable(session, target, side)
    hit = place(session, item, position) if position is not None else None
    pins = changed(original.pins, action, key, hit, changes or {})
    membrane_edits.install(session, item, side, replace(original, pins=pins))
