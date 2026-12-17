"""Project guided constructions and identify private tissue sources."""

from dataclasses import replace
from typing import Any

from anthroforge.core import guide_support
from anthroforge.core.construction import Curve
from anthroforge.core.points import Anchor, Point
from anthroforge.core.surfaces import Surface
from anthroforge.core.tissues import TissueVCP

from . import object_revisions

LOST_DESTINATION = "This checkpoint disappears during the move. Choose another destination."


def sources(doc: Any, target: str) -> tuple[Any, ...]:
    muscle = doc.object(target)
    if not isinstance(muscle, TissueVCP):
        raise ValueError("Select a VCP to move.")
    source = doc.object(muscle.source)
    uses = (*source.curves, *source.guide_boundaries) if isinstance(source, Surface) else ()
    ids = {source.id, *(use.curve for use in uses)}
    if isinstance(source, Anchor):
        ids.add(source.source)
    for key in ids:
        others = doc.registry.consumers.get(key, frozenset()) - ids - {target}
        if others:
            names = ", ".join(doc.object(other).name for other in sorted(others))
            raise ValueError(f"{doc.object(key).name} is shared with {names}.")
    return tuple(item for item in doc.objects if item.id in ids or (item.id == target and guide_support.witnesses(item)))


def remap_corrections(item, hits):
    values = iter(hits)
    parts = []
    for part in item.parts:
        sides = {}
        for key in ("a", "b"):
            side = getattr(part, key)
            strokes = tuple(replace(c, hit=next(values)) for c in side.corrections)
            pins = tuple(replace(pin, hit=next(values)) for pin in side.pins)
            sides[key] = replace(side, corrections=strokes, pins=pins)
        parts.append(replace(part, **sides))
    return replace(item, parts=tuple(parts))


def with_hits(item: Any, hits: Any) -> Any:
    if isinstance(item, TissueVCP):
        value = remap_corrections(item, hits)
    elif isinstance(item, Curve):
        value = replace(item, points=tuple(replace(p, guide=h) for p, h in zip(item.points, hits, strict=True)))
    elif hasattr(item, "rebound"):
        value = item.rebound(hits)
    elif isinstance(item, Surface):
        extra = {"support_layer": hits[0].layer} if hasattr(item, "support_layer") else {}
        value = replace(item, guide_interior=hits[0], **extra)
    elif isinstance(item, Point):
        value = replace(item, guide=hits[0])
    else:
        raise ValueError("Expected a guided construction.")
    return object_revisions.authored(item, value)


def disappearing(doc, target):
    """Outputs that lose their support entirely when this tissue leaves."""
    from anthroforge.core import guide_support

    from . import guide_layers

    guide = doc.guiding_surface
    source = guide_support.support(doc, doc.object(target))
    if not source or any(target in group.objects for group in guide.orphans):
        return set()
    peers = any(row.owner != target for row in guide_layers.tissues(doc, source))
    start = guide.index(source) + 1
    return {row.id for i, row in enumerate(guide.layers[start:])
            if not row.enclosure and not (peers and i == 0)}
