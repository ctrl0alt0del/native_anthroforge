"""Exact attachment inputs, independent of resource handles and floating-point tolerances."""

from dataclasses import replace

from .entities import SCP, AttachmentReceipt
from .joints import graph_pair, provenance
from .results import geometry_asset

EVALUATOR_VERSION = 3  # Re-evaluate poses saved with SCP surface anchors (removed in 0.5.2).


def receipt(
    child: SCP, parent: SCP, reflections: dict[str, tuple[float, ...]] | None = None
) -> AttachmentReceipt:
    surface = graph_pair(child, parent)  # A joint reads its parent's graph; ORIGIN only its pose.
    return AttachmentReceipt(
        parent.id,
        parent.matrix,
        parent.geometry_offset if surface else (0.0, 0.0, 0.0),
        parent_input(child, parent) if surface else "",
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
) -> set[str]:
    lookup, changed = {item.id: item for item in entities}, set()
    for item in entities:
        if item.id not in requested or not item.parent:
            continue
        parent = lookup[item.parent]
        if item.parent in changed or needs_update(item, parent, reflections):
            changed.add(item.id)
    return changed


def parent_input(child: SCP, parent: SCP) -> str:
    return provenance(child, parent) if graph_pair(child, parent) else geometry_asset(parent)


def needs_update(
    child: SCP, parent: SCP, reflections: dict[str, tuple[float, ...]] | None
) -> bool:
    return (
        child.status != "ready" or parent.status != "ready"
        or child.pose_receipt != observed_receipt(child, parent, reflections)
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
