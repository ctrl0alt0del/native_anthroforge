"""Reviewed capture policy over unchanged production attachment services."""

from dataclasses import replace
from functools import partial
from typing import Any

from anthroforge.core.entities import SCP
from anthroforge.core.skeleton_update import BoneChange, Finding

from . import (
    assembly_evidence,
    evaluation,
    graph_hooks,
    object_revisions,
    property_transforms,
    reconciliation,
    scp_surface_parents,
    skeleton_correspondence,
    skeleton_placements,
    surface_providers,
)
from .entity_revisions import GEOMETRY_FIELDS, differs


def changes(context: Any, p: Any) -> tuple[BoneChange, ...]:
    result = []
    for original in p.selection.records.values():
        if not isinstance(original, SCP):
            continue
        target = p.ids[original.id]
        after = context.document.entity(target)
        before = context.baseline.index.entities.get(target)
        compatible = bool(before) and skeleton_correspondence.material(
            context, p, before, after, original
        )
        result.append(change(original.id, before, after, compatible))
    return tuple(result)


def change(source: str, before: Any, after: Any, compatible: bool) -> BoneChange:
    placement = before is None or differs(before, after, ("matrix", "geometry_offset"))
    construction = before is None or differs(before, after, GEOMETRY_FIELDS)
    return BoneChange(
        source,
        after.id,
        placement,
        construction,
        "verified" if compatible else "unverified",
        before is None,
    )


def capture_bones(context: Any, changes: Any, options: Any) -> list[dict[str, Any]]:
    evidence: list[dict[str, Any]] = []
    for row in changes:
        item = context.document.entity(row.target)
        if not item.parent:
            continue
        if preserves_pose(context, item):
            continue
        capture_bone(context, item, row, evidence)
    return evidence


def preserves_pose(context: Any, item: Any) -> bool:
    if not item.attachment.binding:
        return False
    resolved = resolved_bone(context, item)
    same = property_transforms.equivalent
    valid = (
        resolved.status == "ready"
        and same(item.matrix, resolved.matrix)
        and same(item.geometry_offset, resolved.geometry_offset)
    )
    if valid:
        context.install(replace(item, pose_receipt=resolved.pose_receipt))
    return valid


def resolved_bone(context: Any, item: Any) -> Any:
    _, rows = evaluation.compute(
        context.engine,
        evaluation.payload(context.document, context.assets),
        {item.id},
        set(),
        context.cancel,
    )
    return next(row for row in rows if row.id == item.id)


def capture_bone(context: Any, item: Any, row: Any, evidence: Any) -> None:
    before = context.baseline.index.entities.get(item.id)
    updated = captured_bone(context, item)
    context.install(replace(updated, capture_parent_matrix=(), pose_receipt=None))
    if before is None or updated.attachment != before.attachment:
        record_bone_capture(context, before, updated, evidence)


def captured_bone(context: Any, item: Any) -> Any:
    frame = scp_surface_parents.reflections(context.document, {item.id}).get(item.id)
    return graph_hooks.capture_child(
        context.engine,
        context.document,
        item,
        context.document.entity(item.parent),
        context.assets,
        context.cancel.handle,
        frame,
    )


def record_bone_capture(context: Any, before: Any, item: Any, evidence: Any) -> None:
    context.findings.append(
        Finding(
            "bone_capture:" + item.id,
            item.id,
            "Preserve replacement pose with a recaptured bone attachment.",
            acknowledge=True,
            kind="attachment",
        )
    )
    previous = locations(context, context.baseline, before) if before else []
    evidence.append(
        dict(owner=item.id, before=previous, after=locations(context, context.document, item))
    )


def locations(context: Any, document: Any, item: Any) -> Any:
    provider = partial(surface_providers.snapshot, context.engine, document, context.assets)
    return assembly_evidence.locations(
        context.engine,
        item,
        provider,
        context.assets,
        context.cancel.handle,
        document,
        context.resources.bindings,
    )


def old_frames(context: Any) -> Any:
    originals = context.baseline.index.entities
    entities = tuple(
        replace(
            item,
            matrix=originals[item.id].matrix,
            geometry_offset=originals[item.id].geometry_offset,
        )
        if item.id in context.fixed_poses and item.id in originals
        else item
        for item in context.document.entities
    )
    return replace(context.document, entities=entities)


def rebind_dependents(context: Any, changes: Any, options: Any) -> list[dict[str, Any]]:
    evidence: list[dict[str, Any]] = []
    for row in changes:
        if row.added:
            continue
        triggers = reconciliation.replaced(row.correspondence == "verified")
        for item in reconciliation.dependents(context.baseline, row.target):
            if needs_rebind(context, item, triggers, options):
                rebind(context, item.id, row.target, options, evidence)
    return evidence


def needs_rebind(context: Any, item: Any, triggers: Any, options: Any) -> bool:
    """A reviewable dependent that cannot follow, or one with explicit placement corrections."""
    if not reviewable(context, item.id):
        return False
    corrected = item.id in options.get("placements", {})
    return corrected or not reconciliation.follows(item, triggers)


def reviewable(context: Any, key: str) -> bool:
    return key not in context.fixed_poses and (context.editable is None or key in context.editable)


def rebind(context: Any, owner: str, target: str, options: Any, evidence: Any) -> None:
    key = "rebind:" + owner + ":" + target
    enabled = options.get("rebind", {}).get(key, False)
    context.findings.append(rebind_finding(key, owner, bool(enabled)))
    if not enabled:
        return
    item = context.document.object(owner)
    before = locations(context, context.baseline, context.baseline.object(owner))
    changed = rebound_item(context, item, target)
    context.install(changed if isinstance(item, SCP) else object_revisions.authored(item, changed))
    after = locations(context, context.document, changed)
    evidence.append(dict(owner=owner, target=target, before=before, after=after))


def rebind_finding(key: str, owner: str, enabled: bool) -> Finding:
    return Finding(
        key,
        owner,
        "Recapture attachment on replacement surface.",
        blocking=not enabled,
        acknowledge=enabled,
        kind="attachment",
    )


def rebound_item(context: Any, item: Any, target: str) -> Any:
    return skeleton_placements.apply(context, old_frames(context), item, target)
