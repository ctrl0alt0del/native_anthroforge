"""Prepare a direct VCP source in the same undo transaction as tissue creation."""

from dataclasses import replace
from typing import Any

from anthroforge.core.construction import Curve
from anthroforge.core.curve_engines import GeodesicSettings
from anthroforge.core.points import Point
from anthroforge.core.tissue_policy import domain

from . import guide_landmarks, object_operations


def source(session: Any, identity: str, layer: str = "") -> Any:
    item = object_operations.editable(session, identity)
    from anthroforge.core import guide_support
    support = guide_support.identity(item, layer or session.document.guiding_surface.active)
    if layer and layer != support:
        raise ValueError("The construction belongs to a different guiding surface layer.")
    guide_landmarks.mesh(session.document, session.resources, support)
    updated = bound_source(session, item, support)
    domain(updated)
    if updated is not item:
        object_operations.install(session, updated)
    return session.document.object(identity)


def bound_source(session: Any, item: Any, support: str) -> Any:
    if type(item) is Point:
        return guide_landmarks.placed_point(session, item, item.position, support) if not item.guide else item
    elif type(item) is Curve and item.engine == "BEZIER":
        from .guided_knots import bind
        return bind(session, item, replace(item, engine_settings=GeodesicSettings()), support)
    return item
