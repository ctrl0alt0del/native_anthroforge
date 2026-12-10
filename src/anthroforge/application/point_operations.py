"""Construction points and independently captured anatomical Anchors."""

from dataclasses import replace
from typing import Any

from anthroforge.core.points import Anchor, Point

from . import guide_landmarks, object_creation, object_operations
from .operations import require_name


def create(session: Any, name: str = "Point", position: Any = None, guided: bool = False, **placement: Any) -> str:
    state = object_creation.placement(
        session, placement.get("parent", ""), placement.get("owner", ""), placement.get("values")
    )
    item = Point(
        name=require_name(name), position=tuple(position or session.workspace.cursor), **state
    )
    if guided:
        item = guide_landmarks.placed_point(session, item, item.position, placement.get("layer", ""))
    session.replace_document(objects=(*session.document.objects, item))
    return item.id


def point(session: Any, target: str) -> Point:
    item = object_operations.editable(session, target)
    if not isinstance(item, Point):
        raise ValueError("This operation requires a construction Point or Anchor.")
    return item


def update(session: Any, target: str, position: Any) -> None:
    item = point(session, target)
    if isinstance(item, Anchor):
        raise ValueError("Edit the defining Point of an Anchor.")
    from .guide_landmarks import placed_point

    updated = placed_point(session, item, position) if item.guide else replace(item, position=tuple(position))
    object_operations.install(session, updated)


def place_on_guide(session: Any, target: str, layer: str = "") -> None:
    """Give a free Point a guide landmark at its nearest position on the layer (active by default)."""
    item = point(session, target)
    if type(item) is not Point or item.guide:
        raise ValueError("Choose a Point that is not on a guide yet.")
    object_operations.install(session, guide_landmarks.placed_point(session, item, item.position, layer))


def anchor(session: Any, source: str, name: str = "Anchor") -> dict[str, str]:
    item = point(session, source)
    if type(item) is not Point or not item.guide:
        raise ValueError("Choose a guided Point to define the Anchor.")
    from .point_evaluation import guide_anchor
    value = Anchor(source=item.id, name=require_name(name), guide=item.guide,
                   position=item.position, matrix=item.matrix, parent=item.parent, owners=item.owners)
    value = guide_anchor(session.document, session.resources, value)
    session.replace_document(objects=(*session.document.objects, value))
    return dict(object_id=value.id)


def rebind(session: Any, target: str) -> None:
    item = point(session, target)
    if not isinstance(item, Anchor):
        raise ValueError("Select a guide Anchor.")
    from . import anchor_tasks
    source = point(session, item.source)
    object_operations.install(session, replace(item, guide=source.guide, material_angle=0.0))
    return anchor_tasks.request(session, item.id)


def follow(item: Any, changed: Any) -> Any:
    if isinstance(item, Anchor) and item.source == changed.id:
        return replace(item, guide=changed.guide, material_angle=0.0, position=changed.position, matrix=changed.matrix,
                       parent=changed.parent)
    return item
