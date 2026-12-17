"""Resolve construction and tissue support from their material witnesses."""

from typing import Any

from . import attachment_references
from .guiding_surface import ROOT
from .results import Port
from .tissues import TissueVCP


def witnesses(item: Any) -> tuple[Any, ...]:
    from .membranes import DirectMembrane

    if isinstance(item, TissueVCP):
        return tuple(c.hit for p in item.parts for side in (p.a, p.b) for c in side.landmarks())
    if isinstance(item, DirectMembrane):
        return item.hits()
    hits = [getattr(item, "guide", None), getattr(item, "guide_interior", None)]
    if getattr(item, "engine", "") == "GEODESIC":
        hits.extend(point.guide for point in item.points)
    return tuple(hit for hit in hits if hit)


def on_layer(item: Any, layer: str) -> bool:
    """Whether a construction reads the layer, through a landmark or a GUIDE_LAYER reference."""
    refs = attachment_references.references(item)
    if any(r.role == "GUIDE_LAYER" and r.target == layer for r in refs):
        return True
    return any(hit.layer == layer for hit in witnesses(item))


def identity(item: Any, default: str = ROOT) -> str:
    layers = {hit.layer for hit in witnesses(item)}
    if getattr(item, "support_layer", ""):
        layers.add(item.support_layer)
    if len(layers) > 1:
        raise ValueError(f"{item.name} has landmarks on different guide layers.")
    return next(iter(layers), default)


def support(document: Any, item: Any) -> str:
    source = document.object(item.source) if isinstance(item, TissueVCP) else item
    return identity(source)


def port(document: Any, layer: str) -> Port:
    return Port(str(document.id), "skin_" + document.guiding_surface.layer(layer).output)


def require_boundaries(document: Any, curves: Any, layer: str) -> None:
    for key in curves:
        item = document.object(key)
        if getattr(item, "engine", "") != "GEODESIC" or identity(item) != layer:
            raise ValueError(f"{item.name} must be a geodesic on the same guiding surface layer.")
