"""Fill sparse pointer intervals with visible guide hits before physical resampling."""

import numpy as np

from anthroforge.core.entities import IDENTITY
from anthroforge.native.mesh import NativeCancellation

from . import walk
from .geometry import MAX_STEPS, checked_path, interpolate, length, view_origins
from .neighborhood import project


def spacing(width, preview=False):
    return width / (4 if preview else 8)


def long_steps(steps, width):
    return steps > width / 2


def pick_between(mesh, targets, view, cancel):
    event = NativeCancellation.event(cancel)
    origins = view_origins(mesh, targets, view)
    result = np.full_like(targets, np.nan)
    for index, (origin, target) in enumerate(zip(origins, targets, strict=True)):
        if event.is_set():
            raise ValueError("Cancelled guide sampling.")
        hit = mesh.engine.pick(mesh, IDENTITY, origin, target - origin)
        if hit:
            result[index] = hit[4:7]
    return result


def intervals(points, counts):
    indices = np.r_[0, counts.cumsum()]
    anchors = np.zeros(indices[-1] + 1, dtype=bool)
    anchors[indices] = True
    return interpolate(indices, points, np.arange(len(anchors))), anchors


def refine_jumps(mesh, points, anchors, width, view, cancel):
    # Four bisections take a width/8 interval to the final mask pitch (width/128).
    budget = MAX_STEPS - np.count_nonzero(~anchors)
    for _ in range(4):
        steps = length(np.diff(points, axis=0))
        jumps = np.flatnonzero(long_steps(steps, width))
        if not len(jumps) or len(jumps) > budget:
            break
        targets = (points[jumps] + points[jumps + 1]) / 2
        hits = pick_between(mesh, targets, view, cancel)
        points = np.insert(points, jumps + 1, hits, axis=0)
        anchors = np.insert(anchors, jumps + 1, False)
        budget -= len(jumps)
    return points, anchors


def continuity(mesh, points, width, cancel):
    # Misses (NaN) and depth jumps must break the path before interpolation.
    steps = length(np.diff(points, axis=0))
    same = np.isfinite(steps) & ~long_steps(steps, width)
    atlas = walk.atlas(mesh)
    if atlas.sheets.any():
        valid = np.isfinite(points[:, 0])
        _, _, corners = project(mesh, points[valid], cancel)
        sheets = np.full(len(points), -1)
        sheets[valid] = atlas.sheets[atlas.faces(corners)]
        same &= np.diff(sheets) == 0
    return same


def connected(points, anchors, continuous):
    # A surface seen only between two real hits must not receive an unrelated stroke.
    boundaries = np.r_[0, np.flatnonzero(~continuous) + 1, len(points)]
    for start, end in zip(boundaries[:-1], boundaries[1:], strict=True):
        if end - start >= 2 and anchors[start:end].any():
            yield points[start:end]


def paths(mesh, segments, width, view, cancel):
    if not view:
        yield from segments
        return
    stride = spacing(width)
    for segment in segments:
        points, axis, _ = checked_path(segment, stride)
        counts = np.maximum(1, np.ceil(np.diff(axis) / stride)).astype(int)
        if counts.max() == 1:
            yield points
            continue
        dense, anchors = intervals(points, counts)
        dense[~anchors] = pick_between(mesh, dense[~anchors], view, cancel)
        dense, anchors = refine_jumps(mesh, dense, anchors, width, view, cancel)
        yield from connected(dense, anchors, continuity(mesh, dense, width, cancel))
