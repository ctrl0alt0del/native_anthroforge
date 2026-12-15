"""Prepare a direct VCP source in the same undo transaction as tissue creation."""

from typing import Any

from anthroforge.core.tissue_policy import domain

from . import guide_landmarks, object_operations


def source(session: Any, identity: str, layer: str = "") -> Any:
    item = object_operations.editable(session, identity)
    from anthroforge.core import guide_support
    support = guide_support.identity(item, layer or session.document.guiding_surface.active)
    if layer and layer != support:
        raise ValueError("The construction belongs to a different guiding surface layer.")
    from .guide_layers import require_assignable

    domain(item)
    require_assignable(session.document, session.resources, support)
    guide_landmarks.mesh(session.document, session.resources, support)
    return item
