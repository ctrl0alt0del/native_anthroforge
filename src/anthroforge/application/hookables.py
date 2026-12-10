"""Where hook offsets enter each hookable object's evaluation (architecture_052 A7).

A free Point takes them after its evaluated position. A free Curve takes them on its control
records before sampling. Graph controls join with the graph construction (stage B)."""

from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core.construction import Curve, CurvePoint
from anthroforge.core.entities import IDENTITY
from anthroforge.core.hooks import ElementRef, curve_part
from anthroforge.native.construction import matrix

from . import hook_evaluation
from .object_frames import Frames

FIELDS = {"point": "position", "left": "left", "right": "right"}


def point_position(engine: Any, document: Any, key: str, world: tuple[float, ...]) -> Any:
    if not hook_evaluation.bound(document, key):
        return world
    element = ElementRef("POINT", key)
    return hook_evaluation.offset(engine, document, {element: world})[element]


def hooked_curve(engine: Any, document: Any, curve: Curve, cancel: int = 0) -> Curve:
    """The curve with every bound point and handle moved; unbound elements are unchanged."""
    elements = {b.element for _, b in hook_evaluation.bound(document, curve.id)}
    if not elements:
        return curve
    frame = Frames(engine, document).world(curve.id)
    points = {p.id: p for p in curve.points}
    world = {e: transformed(frame, local(points, e)) for e in elements}
    moved = hook_evaluation.offset(engine, document, world, cancel)
    inverse = matrix(engine, frame, IDENTITY, relative=True)
    for element, position in moved.items():
        point_id, part = curve_part(element.part)
        values = {FIELDS[part]: transformed(inverse, position)}
        points[point_id] = replace(points[point_id], **values)
    return replace(curve, points=tuple(points[p.id] for p in curve.points))


def local(points: dict[str, CurvePoint], element: ElementRef) -> tuple[float, ...]:
    point_id, part = curve_part(element.part)
    return getattr(points[point_id], FIELDS[part])


def transformed(frame: Any, position: Any) -> tuple[float, ...]:
    rows = np.asarray(frame, dtype=float).reshape((4, 4))
    return tuple((rows[:3, :3] @ np.asarray(position, dtype=float) + rows[:3, 3]).tolist())
