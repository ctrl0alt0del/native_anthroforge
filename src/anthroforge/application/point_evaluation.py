"""Point coordinate access and guide Anchor frame resolution."""

from dataclasses import replace
from typing import Any

from anthroforge.core.points import Anchor, Point

from . import hookables
from .object_frames import Frames


def position(engine: Any, document: Any, item: Point) -> tuple[float, ...]:
    if isinstance(item, Anchor):
        if not item.resolved_position:
            raise ValueError("Anchor has no accepted resolved position.")
        return item.resolved_position
    world = tuple(engine.world_point(Frames(engine, document).world(item.id), item.position))
    return hookables.point_position(engine, document, item.id, world)


def evaluated(engine, document, resources, item, cancel):
    return guide_anchor(document, resources, item, cancel)


def with_frame(item: Anchor, frame: Any) -> Anchor:
    return replace(
        item,
        resolved_position=tuple(frame[[3, 7, 11]].tolist()),
        resolved_frame=tuple(frame.tolist()),
    )


def guide_anchor(document, resources, item, cancel=0):
    from .guide_landmarks import resolved_pose

    hit, frame, angle = resolved_pose(document, resources, item, cancel)
    return with_frame(replace(item, guide=hit, material_angle=angle), frame.reshape(16))
