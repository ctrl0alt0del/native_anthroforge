"""One rest evaluation and paired material layout for all Direct Membrane laws."""

import numpy as np

from anthroforge.native import construction, tissue_shapes

from . import (
    membrane_customization,
    membrane_field,
    membrane_pins,
    membrane_placement,
    membrane_strategies,
    membrane_thickness,
)
from .membrane_preparation import prepare
from .tissue_output import TissueOutput


def evaluate(doc, resources, item, cancel):
    prepared = prepare(doc, resources, item, cancel)
    part = item.parts[0]
    neutral = membrane_customization.baseline(doc, prepared, item)
    original = side_height(prepared, part.a, "A", neutral)
    a = membrane_customization.heights(prepared, item, original)
    b = side_height(prepared, part.b, "B") if item.both_sides else np.zeros_like(a)
    field = next((f.values for f in item.fields if f.name == "INFLATION"), ())
    if field:
        a = a + np.asarray(field) * part.a.inflation.amount
    a = membrane_customization.define(prepared, item, original, a)
    mesh = assemble(prepared, item, a, b)
    return TissueOutput(mesh=mesh, diagnostics=())


def side_height(prepared, side, label, neutral=None):
    try:
        return height(prepared, side, neutral)
    except ValueError as error:
        raise ValueError(f"Direct Membrane side {label}: {error}") from error


def height(prepared, side, neutral=None):
    settings = side.inflation
    if not settings.enabled:
        return np.zeros(prepared.base.counts[0])
    values = membrane_strategies.baseline(prepared, settings) if neutral is None else neutral
    heights = membrane_field.smooth(prepared, values, side.smoothing)
    heights = membrane_pins.adjust(prepared, heights, side)
    if side.corrections:
        heights += membrane_thickness.corrections(prepared, side.corrections)
    return np.maximum(settings.minimum, heights)


def assemble(prepared, item, a, b):
    if not np.isfinite(a).all() or not np.isfinite(b).all() or min(a.min(), b.min()) < 0:
        raise ValueError("Membrane heights must be finite and nonnegative.")
    prepared.check_cancelled()
    points = membrane_placement.panels(prepared, item, a, b)
    if not np.isfinite(points).all():
        raise ValueError("Membrane placement produced non-finite coordinates.")
    # Explicit weights bypass native global rim normalization. Only topology is reused.
    shell = tissue_shapes.normal(
        prepared.base, item.parts[0].a.inflation, np.ones_like(a), item.reverse, prepared.cancel
    )
    return construction.deformed(shell, points, prepared.cancel)
