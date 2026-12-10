"""Picking in the graph SCP editor viewport: the control, branch or pruned branch nearest a view
ray, within a tolerance that grows with depth like a fixed number of pixels."""

from typing import Any

import numpy as np
from numpy.typing import NDArray

from .graph_editor_scene import Pickables

PIXELS = 9.0  # Pick tolerance.


def pick(
    picking: Pickables, origin: Any, direction: Any, pixel: float, kinds: tuple[str, ...]
) -> tuple[str, int] | None:
    """The nearest pickable of kinds ("control", "branch", "pruned"): controls win over segments.
    pixel is the world size of one pixel at unit depth."""
    o, d = np.asarray(origin, float), np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    if "control" in kinds:
        hit = _nearest(point_gaps(picking.controls, o, d), pixel)
        if hit is not None:
            return "control", hit
    found = [_segment_hit(name, picking, o, d, pixel) for name in ("branch", "pruned")]
    hits = [h for h, name in zip(found, ("branch", "pruned"), strict=True) if h and name in kinds]
    return min(hits, key=lambda h: h[0])[1] if hits else None


def _segment_hit(
    name: str, picking: Pickables, o: NDArray[Any], d: NDArray[Any], pixel: float
) -> tuple[float, tuple[str, int]] | None:
    segments, owners = (
        (picking.segments, picking.branches)
        if name == "branch"
        else (picking.pruned, picking.pruned_index)
    )
    ratios = _segment_ratio(segments, o, d)
    hit = _nearest(ratios, pixel)
    return None if hit is None else (float(ratios[hit]), (name, int(owners[hit])))


def _nearest(ratios: NDArray[Any], pixel: float) -> int | None:
    if len(ratios) == 0:
        return None
    best = int(np.argmin(ratios))
    return best if ratios[best] <= PIXELS * pixel else None


def point_gaps(
    points: NDArray[Any], o: NDArray[Any], d: NDArray[Any], perspective: bool = True
) -> NDArray[Any]:
    """Perpendicular ray distances, normalized by depth for perspective picking."""
    if len(points) == 0:
        return np.empty(0)
    offsets = np.asarray(points, float) - o
    depth = offsets @ d
    distance = np.linalg.norm(offsets - depth[:, None] * d, axis=1)
    if perspective:
        distance = distance / np.maximum(depth, 1e-12)
    return np.where(depth > 1e-12, distance, np.inf)


def _segment_ratio(segments: NDArray[Any], o: NDArray[Any], d: NDArray[Any]) -> NDArray[Any]:
    """Angular pick distance of each segment's point nearest the ray."""
    if len(segments) == 0:
        return np.empty(0)
    a, b = segments[:, 0], segments[:, 1]
    edge = b - a
    w = a - o
    ee, ed, we, wd = (edge * edge).sum(1), edge @ d, (w * edge).sum(1), w @ d
    denominator = np.maximum(ee - ed * ed, 1e-30)
    t = np.clip((ed * wd - we) / denominator, 0.0, 1.0)
    nearest = a + t[:, None] * edge
    return point_gaps(nearest, o, d)
