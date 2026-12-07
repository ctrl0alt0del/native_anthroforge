"""Construct retained harmonic bindings in the immutable capture space."""

from types import SimpleNamespace

import numpy as np

from .capture import capture_bone
from .field import solve_field
from .geometry import raw
from .rays import Skeleton
from .trace import extension, sample, scalar


def spacing(points):
    span = np.ptp(points, axis=0)
    if not np.isfinite(span).all() or span.max() <= 0:
        raise ValueError("Cannot capture a guide with empty spatial extent.")
    distance = min(0.14, float(span.max()) / 24)
    # Bound grid storage on large imported models; keep the study spacing for its skeleton.
    while np.prod(np.ceil(span / distance) + 10) > 4_000_000:
        distance *= 1.25
    return distance


def context(data):
    distance = spacing(data["x"])
    origin, mask, values = solve_field(data, distance)
    parts = list(raw(data))
    return SimpleNamespace(
        h=distance,
        origin=origin,
        parts=parts,
        values=values,
        x=data["x"],
        mask=mask.astype(np.uint8),
        index=extension(mask),
        sk=Skeleton(parts),
    )


def capture(data):
    ctx = context(data)
    q = (ctx.x - ctx.origin) / ctx.h
    weights = np.column_stack(
        [sample(scalar(ctx.values, ctx.index, i), q) for i in range(len(ctx.parts))]
    )
    blocks = [capture_bone(ctx, i, weights) for i in range(len(ctx.parts))]
    return normalized([row for row in blocks if row is not None], len(q))


def normalized(blocks, count):
    if not blocks:
        raise ValueError("Harmonic capture found no bone influences.")
    arrays = {key: np.concatenate([r[key] for r in blocks]) for key in blocks[0]}
    ids = arrays["point_ids"]
    sums = np.bincount(ids, weights=arrays["weights"], minlength=count)
    if np.any(sums <= 0):
        raise ValueError("A guide vertex has no harmonic attachment.")
    arrays["weights"] /= sums[ids]
    return arrays
