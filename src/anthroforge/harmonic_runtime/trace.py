from types import SimpleNamespace

import numpy as np
from scipy import ndimage as nd

from .geometry import normal


def sample(volume, idx, order=1):
    return nd.map_coordinates(volume, idx.T, order=order, mode="nearest", prefilter=False)


def gradient(field, x):
    return np.stack([sample(axis, x) for axis in field], axis=1)


def step(field, pos, h):
    g = gradient(field, pos)
    mid = pos + 0.125 * normal(g)
    v = gradient(field, mid)
    return 0.25 * h * normal(v), np.linalg.norm(v, axis=1) > 1e-8


def advance(ctx, field, trace, active):
    pos = trace.xyz[active]
    indices = (pos - ctx.origin) / ctx.h
    delta, live = step(field, indices, ctx.h)
    inside = sample(ctx.mask.astype(np.uint8, copy=False), indices, 0) > 0
    hits, length = ctx.sk.cast(pos, delta)
    hit = hits >= 0
    trace.face[active[hit]] = hits[hit]
    trace.xyz[active] = pos + normal(delta) * length[:, None]
    trace.status[active[hit]] = np.where(ctx.sk.owner[hits[hit]] == ctx.bone, 1, -1)
    trace.status[active[~hit & ~live]] = -2
    trace.status[active[~hit & ~inside]] = -3


def follow(ctx, field, points):
    n = len(points)
    trace = SimpleNamespace(xyz=points.copy(), status=np.zeros(n, int), face=np.full(n, -1, int))
    for _ in range(640):
        active = np.flatnonzero(trace.status == 0)
        if not len(active):
            break
        advance(ctx, field, trace, active)
    trace.status[trace.status == 0] = -4
    return trace


def extension(mask):
    index = np.full(mask.shape, -1, int)
    index[mask] = np.arange(mask.sum())
    nearest = nd.distance_transform_edt(~mask, return_distances=False, return_indices=True)
    return index[tuple(nearest)]


def scalar(values, index, bone):
    return nd.gaussian_filter(values[:, bone][index], 0.65)
