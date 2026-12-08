"""Reviewed world-space goals are captured in the replacement surface's old bone frame."""

from typing import Any

from anthroforge.core.entities import IDENTITY
from anthroforge.core.fibers import AttachedCurve
from anthroforge.native import components, construction

from . import reconciliation, surface_providers


def normalized(document: Any, options: Any) -> dict[str, Any]:
    result = dict(options, placements={}, rebind=dict(options.get("rebind", {})))
    for owner, goals in options.get("placements", {}).items():
        for point, value in goals.items():
            source, key = canonical(document, owner, point)
            values = result["placements"].setdefault(source, {})
            if key in values and values[key] != value:
                raise ValueError("A shared junction has conflicting placement corrections.")
            values[key] = dict(value)
            result["rebind"]["rebind:" + source + ":" + value["target"]] = True
    return result


def canonical(document: Any, owner: str, point: str) -> tuple[str, str]:
    item = document.object(owner)
    if not isinstance(item, AttachedCurve):
        return owner, point
    selected = next((p for p in item.points if p.id == point), None)
    if selected and selected.junction:
        shared = next(j.source for j in document.junctions if j.id == selected.junction)
        return shared.curve, shared.point
    return owner, point


def apply(context: Any, old_frames: Any, item: Any, target: str) -> Any:
    """Recapture in the old bone frame, moving reviewed samples to their corrected goals."""
    capture = reconciliation.Recapture(
        context.engine, context.baseline, old_frames, context.resources, context.cancel.handle
    )
    options = context.options.get("placements", {}).get(item.id, {})
    if not options:
        return reconciliation.rebound(capture, item, target)
    goals = converted(context, old_frames, item, target, options)
    return reconciliation.placed(capture, item, target, goals)


def converted(context: Any, old_frames: Any, item: Any, target: str, options: Any) -> Any:
    refs, goals = reconciliation.references(item), {}
    for key, value in options.items():
        reference = refs.get(key) or refs.get(key.rsplit(":", 1)[0])
        if reference is None:
            raise ValueError("Placement correction no longer identifies an attachment.")
        if reference.target != target:
            continue
        require_reference(reference, value)
        goals[key] = old_position(context, old_frames, reference, value["position"])
    return goals


def require_reference(reference: Any, value: Any) -> None:
    if (value.get("target"), value.get("role"), value.get("instance", "")) != (
        reference.target,
        reference.role,
        reference.instance,
    ):
        raise ValueError("Placement corrections cannot change anatomical targets or roles.")


def old_position(context: Any, old_frames: Any, reference: Any, point: Any) -> Any:
    args = context.engine, context.document, context.assets, reference
    current = surface_providers.get(*args).frame
    previous = surface_providers.get(context.engine, old_frames, context.assets, reference).frame
    inverse = construction.matrix(context.engine, current, IDENTITY, relative=True)
    transform = construction.matrix(context.engine, previous, inverse)
    return tuple(components.transformed(context.engine, [point], transform)[0])


