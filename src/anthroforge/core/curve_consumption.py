"""Live curve references belong to their surface consumer (SCPs read no curves since
milestone 3)."""

from dataclasses import replace

from .curve_uses import CurveUse
from .surfaces import Surface


def uses(item: object) -> tuple[CurveUse, ...]:
    return item.curves if isinstance(item, Surface) else ()


def with_uses(item: Surface, sources: tuple[CurveUse, ...]) -> Surface:
    return replace(item, curves=sources)
