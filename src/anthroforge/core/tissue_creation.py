"""Creation eligibility includes construction that can obtain independent anatomical binding."""

from .construction import Curve
from .points import Point
from .surfaces import Surface


def domain(source: object) -> str | None:
    if type(source) is Point:
        return "POINT"
    if type(source) is Curve and source.engine in ("BEZIER", "GEODESIC"):
        return "CURVE"
    if type(source) is Surface and source.guide_interior:
        return "SURFACE"
    return None


def attached(source: object) -> bool:
    return bool(getattr(source, "guide", None) or getattr(source, "guide_interior", None)
                or getattr(source, "engine", "") == "GEODESIC")
