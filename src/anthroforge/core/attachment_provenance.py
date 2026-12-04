"""Exact attachment inputs, independent of resource handles and floating-point tolerances."""

from dataclasses import replace

from .entities import SCP, AttachmentReceipt
from .results import geometry_asset

EVALUATOR_VERSION = 2  # Re-evaluate poses saved with the indexed approximation of material frames.


def receipt(
    child: SCP, parent: SCP, reflections: dict[str, tuple[float, ...]] | None = None
) -> AttachmentReceipt:
    surface = child.attachment.parent_mode == "SURFACE_NEAREST"
    return AttachmentReceipt(
        parent.id,
        parent.matrix,
        parent.geometry_offset if surface else (0.0, 0.0, 0.0),
        geometry_asset(parent) if surface else "",
        child.matrix,
        child.geometry_offset,
        child.attachment,
        EVALUATOR_VERSION,
        parent_reflection=(reflections or {}).get(child.id, ()),
    )


def required(
    entities: list[SCP],
    requested: set[str],
    reflections: dict[str, tuple[float, ...]] | None = None,
    compatible: set[str] | None = None,
) -> set[str]:
    lookup, changed = {item.id: item for item in entities}, set()
    for item in entities:
        if item.id not in requested or not item.parent:
            continue
        parent = lookup[item.parent]
        prior_matches = compatible is not None and item.id in compatible
        if item.parent in changed or needs_update(item, parent, reflections, prior_matches):
            changed.add(item.id)
    return changed


def needs_update(
    child: SCP, parent: SCP, reflections: dict[str, tuple[float, ...]] | None,
    compatible: bool = False,
) -> bool:
    previous = child.pose_receipt
    if compatible and previous is not None:
        previous = replace(previous, evaluator_version=EVALUATOR_VERSION)
    return (
        child.status != "ready" or parent.status != "ready"
        or previous != observed_receipt(child, parent, reflections)
    )


def observed_receipt(
    child: SCP, parent: SCP, reflections: dict[str, tuple[float, ...]] | None = None
) -> AttachmentReceipt:
    effective = child.pose_receipt.effective if child.pose_receipt else None
    return replace(receipt(child, parent, reflections), effective=effective)


def accepted(
    entities: list[SCP],
    evaluated: set[str],
    reflections: dict[str, tuple[float, ...]] | None = None,
) -> list[SCP]:
    lookup = {item.id: item for item in entities}
    return [
        replace(item, pose_receipt=receipt(item, lookup[item.parent], reflections))
        if item.id in evaluated and item.parent and item.status == "ready"
        else item
        for item in entities
    ]
