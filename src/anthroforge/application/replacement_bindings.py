"""Recapture services for Fibers and tissue goals on owned worker snapshots; which dependents
are recaptured is decided by `reconciliation`."""

from dataclasses import replace
from typing import Any, cast
from uuid import uuid4

from anthroforge.core.fibers import AttachedCurve, FiberEdit
from anthroforge.native import construction

from . import (
    attachment_candidates,
    fiber_edit_evaluation,
    replacement_placements,
    tissue_region_goals,
)
from .object_frames import Frames


def fiber(
    engine: Any,
    original: Any,
    document: Any,
    resources: Any,
    item: AttachedCurve,
    cancel: int,
    target: str = "",
    capture: Any = None,
    placements: Any = None,
) -> AttachedCurve:
    current, geometry = fiber_shape(engine, original, document, resources, item, target)
    current, geometry = replacement_placements.curve(engine, current, geometry, placements, cancel)
    inputs = engine, current, resources, document, geometry, cancel, capture
    return capture_fiber(item, resources, inputs)


def fiber_shape(
    engine: Any, original: Any, document: Any, resources: Any, item: AttachedCurve, target: str
) -> Any:
    accepted = resources.paths.get(item.result.asset)
    if accepted is None:
        raise ValueError("Wait for this Fiber's accepted shape before replacing its support.")
    current = capture_definition(item, accepted, document, target)
    world = Frames(engine, original).world(item.id)
    geometry = edit_geometry(accepted, world)
    return current, geometry


def capture_fiber(item: AttachedCurve, resources: Any, inputs: Any) -> AttachedCurve:
    _, updated, field = fiber_edit_evaluation.recapture(*inputs)
    resources.attachments[updated.attachment_asset] = field
    return restored_scopes(item, updated)


def capture_definition(item: AttachedCurve, accepted: Any, document: Any, target: str = "") -> AttachedCurve:
    candidates = (
        *attachment_candidates.eligible(document, item.id),
        *(b.reference for b in item.bindings),
    )
    pins = tuple(b.point for b in item.bindings if not target or b.target == target)
    edit = FiberEdit(item.result.asset, tuple(dict.fromkeys(candidates)), rebind=pins, shape=False)
    bindings = tuple(replace(b, capture_scope="CURRENT_PARENT") for b in item.bindings)
    return replace(item, points=accepted.authored.points, edit=edit, bindings=bindings)


def tissue(engine: Any, document: Any, resources: Any, item: Any, target: str, cancel: int) -> Any:
    rows = []
    for row in item.constraints:
        if row.reference is not None and row.reference.target == target:
            batch, material, signature = tissue_region_goals.capture(
                engine, document, resources, item, row.reference, cancel
            )
            key = str(uuid4())
            resources.bindings[key] = batch
            row = replace(row, material_asset=material, binding_asset=key, topology=signature)
        rows.append(row)
    return replace(item, constraints=tuple(rows))


def edit_geometry(accepted: Any, world: Any) -> Any:
    return fiber_edit_evaluation.EditGeometry(
        accepted.path, construction.curve_records(accepted.authored), world
    )


def restored_scopes(before: AttachedCurve, after: Any) -> AttachedCurve:
    scopes = {b.point: b.capture_scope for b in before.bindings}
    bindings = tuple(replace(b, capture_scope=scopes[b.point]) for b in after.bindings)
    return cast(AttachedCurve, replace(after, bindings=bindings, result=before.result))
