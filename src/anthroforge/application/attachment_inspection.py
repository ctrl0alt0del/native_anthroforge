"""Describe captured attachment coordinates and where the child meets its parent."""

from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from anthroforge.core.construction import Control
from anthroforge.core.entities import SCP
from anthroforge.core.results import geometry_asset

from . import attachment_ends
from .control_frames import display_frame
from .inspection_context import InspectionContext

if TYPE_CHECKING:
    from .session import Session


def frame(session: "Session | InspectionContext", item: Any) -> dict[str, Any]:
    from .object_frames import Frames

    try:
        matrix = (
            display_frame(session, item)
            if isinstance(item, Control)
            else Frames(session.engine, session.document).world(item.id)
        )
        return dict(matrix=matrix, available=True, error="")
    except ValueError as error:
        return dict(matrix=(), available=False, error=str(error))


def describe(session: "Session | InspectionContext", item: Any) -> dict[str, Any]:
    if isinstance(item, Control):
        return ordinary(session, item)
    if not isinstance(item, SCP):
        from .construction_inspection import attachment

        return attachment(session, item)
    return anatomical(session, item)


def anatomical(session: "Session | InspectionContext", item: Any) -> dict[str, Any]:
    support, binding = item.parent, item.attachment.binding
    result = dict(settings=asdict(item.attachment), support=support, captured=bool(binding))
    result.update(follow=getattr(item, "follow", ""), owner_frame=frame(session, item))
    result["binding"] = decoded(binding)
    parent = session.document.index.entities.get(support) or session.document.index.controls.get(
        support
    )
    result["support_frame"] = frame(session, parent) if parent else None
    result["support_name"] = parent.name if parent else ""
    result["surface"] = surface(session, parent)
    result["anchors"] = anchors(session, item, parent, binding)
    return result


def decoded(binding: tuple[float, ...]) -> dict[str, Any]:
    """The shared fields of origin and joint bindings: the frame offset and the child anchor."""
    if not binding:
        return {}
    return dict(
        frame_offset_metres=list(binding[15:18]), owner_local_anchor_metres=list(binding[18:21])
    )


def surface(session: "Session | InspectionContext", parent: Any) -> dict[str, Any]:
    key = geometry_asset(parent) if isinstance(parent, SCP) else ""
    return dict(owner=parent.id if parent else "", asset=key, available=bool(key))


def anchors(
    session: "Session | InspectionContext", item: Any, parent: Any, binding: tuple[float, ...]
) -> dict[str, Any]:
    """The child and parent ends of the attachment (`attachment_ends`)."""
    if not binding or not isinstance(parent, SCP):
        return dict(available=False, reason="No captured SCP joint or origin binding.")
    try:
        points = attachment_ends.ends(session, item)
        return dict(available=True, owner_world_metres=points[:3], support_world_metres=points[3:])
    except ValueError as error:
        return dict(available=False, reason=str(error))


def ordinary(session: "Session | InspectionContext", item: Control) -> dict[str, Any]:
    parent = session.document.object(item.follow) if item.follow else None
    return dict(
        settings={},
        support="",
        captured=False,
        binding={},
        follow=item.follow,
        owner_frame=frame(session, item),
        support_name=parent.name if parent else "",
        support_frame=frame(session, parent) if parent else None,
        surface=surface(session, None),
        anchors=dict(available=False, reason="Ordinary following has no anatomical binding."),
    )
