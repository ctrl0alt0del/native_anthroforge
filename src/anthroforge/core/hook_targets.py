"""Which elements a hook may bind (specification_052 §6, Q43).

Free Bézier and polyline Curves, free Points and graph SCP controls. Guide-derived objects
(guided Points, Anchors, guide Fibers) and tissue VCPs are refused."""

from collections.abc import Mapping
from typing import Any

from .construction import Control, Curve
from .fibers import AttachedCurve
from .graph_controls import parse
from .hooks import ElementRef, curve_part
from .points import Point

FREE_CURVE_ENGINES = ("BEZIER", "POLYLINE")


def validate(controls: tuple[Control, ...], records: Mapping[str, Any]) -> None:
    for control in controls:
        for binding in control.bindings:
            require_hookable(binding.element, records)
        if control.follow_part and not graph_control(
            records.get(control.follow), control.follow_part
        ):
            raise ValueError(f"{control.name} follows a control its graph SCP does not have.")


def require_hookable(element: ElementRef, records: Mapping[str, Any]) -> None:
    item = records.get(element.target)
    if item is None:
        raise ValueError(f"A hook binds a missing object: {element.target}")
    if element.kind == "POINT" and not free_point(item):
        raise ValueError(f"Only a free Point can be hooked, not {item.name}.")
    if element.kind == "CURVE" and not free_curve_element(item, element.part):
        raise ValueError(f"Only a point or handle of a free Curve can be hooked: {item.name}.")
    if element.kind == "GRAPH" and not graph_control(item, element.part):
        raise ValueError(f"Only a control of a graph SCP can be hooked: {item.name}.")


def free_point(item: Any) -> bool:
    return type(item) is Point and item.guide is None


def free_curve(item: Any) -> bool:
    return (
        isinstance(item, Curve)
        and not isinstance(item, AttachedCurve)
        and item.engine in FREE_CURVE_ENGINES
        and all(p.guide is None for p in item.points)
    )


def graph_control(item: Any, part: str) -> bool:
    construction = getattr(item, "construction", None)
    return construction is not None and parse(part) in construction.keys


def free_curve_element(item: Any, part: str) -> bool:
    point, _ = curve_part(part)
    return free_curve(item) and any(p.id == point for p in item.points)
