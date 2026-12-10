"""Atomic layer rebinding and reviewed removal of an empty pass-through layer."""

from dataclasses import replace
from typing import Any

from anthroforge.core import guide_support
from anthroforge.core.construction import Curve
from anthroforge.core.fibers import AttachedCurve
from anthroforge.core.points import Anchor, Point
from anthroforge.core.surfaces import Surface
from anthroforge.core.tissues import TissueVCP

from . import guide_bindings, guide_layers, object_revisions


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
    return tuple(item for item in doc.objects if item.id in ids)


def with_hits(item: Any, hits: Any) -> Any:
    if isinstance(item, Curve):
        value = replace(item, points=tuple(replace(p, guide=h) for p, h in zip(item.points, hits, strict=True)))
    elif isinstance(item, Surface):
        extra = {"support_layer": hits[0].layer} if hasattr(item, "support_layer") else {}
        value = replace(item, guide_interior=hits[0], **extra)
    elif isinstance(item, Point):
        value = replace(item, guide=hits[0])
    else:
        raise ValueError("Expected a guided construction.")
    return object_revisions.authored(item, value)


def removal(session: Any, layer: str) -> dict[str, Any]:
    doc = session.document
    parent = guide_layers.parent(doc, layer)
    stage = doc.guiding_surface.layer(layer).stage
    if guide_layers.tissues(doc, parent.id):
        raise ValueError("This layer still receives tissue contributions.")
    if not guide_layers.current(doc, session.resources, layer) or parent.stage.data != stage.data:
        raise ValueError("Wait for the empty layer to match its predecessor.")
    affected = [o.id for o in doc.objects if getattr(o, "support_layer", "") == layer or
                guide_support.on_layer(o, layer)]
    return dict(layer=layer, predecessor=parent.id, constructions=affected)


def delete(session: Any, layer: str, rebind: bool = False, active: str = "") -> None:
    doc = session.document
    review = removal(session, layer)
    if review["constructions"] and not rebind:
        raise ValueError("Review and approve rebinding the affected constructions.")
    guide = doc.guiding_surface
    destination = active if layer == guide.active else guide.active
    rows = tuple(row for row in guide.layers if row.id != layer)
    updated = replace(guide, layers=rows, active=destination)
    objects = tuple(rebound(o, review, updated) if o.id in review["constructions"] else o for o in doc.objects)
    session.replace_document(objects=objects, guiding_surface=updated)
    session.skin_pipeline.evaluate()


def rebound(item: Any, review: Any, guide: Any) -> Any:
    layer = guide.layer(review["predecessor"])
    if isinstance(item, AttachedCurve):
        moved = guide_bindings.moved(item, review["layer"], layer.id)
        return object_revisions.authored(item, moved)
    hits = [replace(h, layer=layer.id) for h in guide_support.witnesses(item)]
    if not hits and hasattr(item, "support_layer"):
        return object_revisions.authored(item, replace(item, support_layer=layer.id))
    return with_hits(item, hits)
