"""Construction points and independently captured anatomical Anchors."""

from dataclasses import replace
from typing import Any

from anthroforge.core.points import Anchor, AttachedPoint, Point

from . import anchor_capture, guide_landmarks, object_creation, object_operations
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
    if isinstance(item, (AttachedPoint, Anchor)):
        raise ValueError(
            "Edit the defining Point of an Anchor, or explicitly rebind an anatomically attached Point."
        )
    from .guide_landmarks import placed_point

    updated = placed_point(session, item, position) if item.guide else replace(item, position=tuple(position))
    object_operations.install(session, updated)


def attach(
    session: Any, source: str, parent: str = "", role: str = ""
) -> dict[str, str]:
    item = point(session, source)
    if type(item) is not Point or any(isinstance(o, Anchor) and o.source == source for o in session.document.objects):
        raise ValueError("This Point defines an Anchor or already has a material attachment.")
    return anchor_capture.create(session, item, parent, role, item.name)


def rebind_point(session: Any, target: str, parent: str, role: str = "", position: Any = None) -> str:
    item = point(session, target)
    if not isinstance(item, AttachedPoint):
        raise ValueError("Select an anatomically attached Point to rebind it.")
    return anchor_capture.rebind(session, item, parent, role, position)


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
