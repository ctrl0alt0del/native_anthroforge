"""Point coordinate access and retained anatomical frame resolution."""

from dataclasses import replace
from typing import Any

from anthroforge.core.points import Anchor, AttachedPoint, Point

from . import surface_providers
from .object_frames import Frames


def position(engine: Any, document: Any, item: Point) -> tuple[float, ...]:
    if isinstance(item, (AttachedPoint, Anchor)):
        if not item.resolved_position:
            raise ValueError("Anchor has no accepted resolved position.")
        return item.resolved_position
    return tuple(engine.world_point(Frames(engine, document).world(item.id), item.position))


def resolve(engine: Any, document: Any, meshes: Any, item: AttachedPoint, cancel: int) -> AttachedPoint:
    provider = surface_providers.get(engine, document, meshes, item.binding.reference)
    if not item.binding.attachment.binding:
        raise ValueError("Anchor has no retained material binding; explicitly rebind it.")
    records = [item.binding.attachment.binding]
    frames = surface_providers.binding_frames(
        provider, meshes, item.binding.material_asset, records, cancel
    )
    return with_frame(item, frames[0])


def with_frame(item: AttachedPoint, frame: Any) -> AttachedPoint:
    return replace(
        item,
        resolved_position=tuple(frame[[3, 7, 11]].tolist()),
        resolved_frame=tuple(frame.tolist()),
    )


def evaluated(engine, document, resources, item, cancel):
    if isinstance(item, Anchor):
        return guide_anchor(document, resources, item, cancel)
    return resolve(engine, document, resources.meshes, item, cancel)


def guide_anchor(document, resources, item, cancel=0):
    from .guide_landmarks import resolved_pose

    hit, frame, angle = resolved_pose(document, resources, item, cancel)
    return with_frame(replace(item, guide=hit, material_angle=angle), frame.reshape(16))
