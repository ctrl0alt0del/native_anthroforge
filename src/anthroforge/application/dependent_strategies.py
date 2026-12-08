"""Registered reconciliation strategies, one per dependent type (AF-45).

The child-SCP and AttachedPoint strategies are transitional: 0.5.2 removes SCP surface
attachment and AttachedPoint (milestone 3 plan, stage D), and their strategies go with them.
Graph joints and hook bindings register theirs when those types arrive (stages C and A2).
"""

from dataclasses import replace
from typing import Any
from uuid import uuid4

from anthroforge.core.attachment_references import targets
from anthroforge.core.entities import SCP
from anthroforge.core.fibers import AttachedCurve
from anthroforge.core.points import AttachedPoint
from anthroforge.core.tissues import TissueVCP
from anthroforge.native import attachments, binding_batches, point_attachments

from . import anchor_capture, point_evaluation, replacement_bindings, surface_queries
from .reconciliation import Recapture, Trigger


def unchanged_surface(triggers: frozenset[Trigger]) -> bool:
    return Trigger.SURFACE_TOPOLOGY_CHANGED not in triggers


class SurfaceDependent:
    """A dependent bound to surface material of the objects `targets` names."""

    def parents(self, item: Any) -> frozenset[str]:
        return targets(item)

    def follows(self, item: Any, triggers: frozenset[Trigger]) -> bool:
        return unchanged_surface(triggers)


class ChildScp:
    description = "Recapture this child SCP's attachment while preserving its current pose."

    def owns(self, item: Any) -> bool:
        return isinstance(item, SCP)

    def parents(self, item: Any) -> frozenset[str]:
        return frozenset((item.parent,)) if item.parent else frozenset()

    def follows(self, item: Any, triggers: frozenset[Trigger]) -> bool:
        return unchanged_surface(triggers) or item.attachment.parent_mode != "SURFACE_NEAREST"

    def recaptured(self, context: Recapture, item: Any, target: str) -> Any:
        meshes = {key: value.mesh for key, value in context.resources.meshes.items()}
        parent = context.document.entity(item.parent)
        return attachments.capture(context.engine, item, parent, meshes, context.cancel)

    def references(self, item: Any) -> dict[str, Any]:
        return {}

    def placed(self, context: Recapture, item: Any, target: str, goals: Any) -> Any:
        raise ValueError("This attachment does not support a surface-placement correction.")


class PointDependent(SurfaceDependent):
    description = "Recapture this Anchor on the same target from its accepted position."

    def owns(self, item: Any) -> bool:
        return isinstance(item, AttachedPoint)

    def recaptured(self, context: Recapture, item: Any, target: str) -> Any:
        return self.bound(context, item, item.resolved_position)

    def references(self, item: Any) -> dict[str, Any]:
        return {item.id: item.binding.reference}

    def placed(self, context: Recapture, item: Any, target: str, goals: Any) -> Any:
        return self.bound(context, item, goals[item.id])

    def bound(self, context: Recapture, item: Any, position: Any) -> Any:
        binding, frame = anchor_capture.bind_point(
            context.engine,
            context.document,
            context.resources.meshes,
            item.binding.reference,
            position,
            context.cancel,
        )
        return point_evaluation.with_frame(replace(item, binding=binding), frame)


class CurveDependent(SurfaceDependent):
    description = "Recapture this Fiber's deformation supports and pins from its accepted shape."

    def owns(self, item: Any) -> bool:
        return isinstance(item, AttachedCurve)

    def recaptured(self, context: Recapture, item: Any, target: str) -> Any:
        return self.placed(context, item, target, None)

    def references(self, item: Any) -> dict[str, Any]:
        return {binding.point: binding.reference for binding in item.bindings}

    def placed(self, context: Recapture, item: Any, target: str, goals: Any) -> Any:
        return replacement_bindings.fiber(
            context.engine,
            context.original,
            context.document,
            context.resources,
            item,
            context.cancel,
            target=target,
            capture=context.capture,
            placements=goals,
        )


class TissueGoalDependent(SurfaceDependent):
    description = "Recapture target-relative tissue region goals on the same target."

    def owns(self, item: Any) -> bool:
        return isinstance(item, TissueVCP)

    def recaptured(self, context: Recapture, item: Any, target: str) -> Any:
        return replacement_bindings.tissue(
            context.engine, context.document, context.resources, item, target, context.cancel
        )

    def references(self, item: Any) -> dict[str, Any]:
        return {row.id: row.reference for row in item.constraints if row.reference is not None}

    def placed(self, context: Recapture, item: Any, target: str, goals: Any) -> Any:
        updated = self.recaptured(context, item, target)
        rows = tuple(corrected_region(context, row, goals) for row in updated.constraints)
        return replace(updated, constraints=rows)


def corrected_region(context: Recapture, row: Any, goals: Any) -> Any:
    """The constraint with the reviewed samples moved to their corrected positions."""
    prefix = row.id + ":"
    selected = {int(k.removeprefix(prefix)): v for k, v in goals.items() if k.startswith(prefix)}
    if not selected:
        return row
    batch = context.resources.bindings[row.binding_asset].records.copy()
    if min(selected) < 0 or max(selected) >= len(batch):
        raise ValueError("Constraint sample no longer exists; review the current region.")
    batch[list(selected)] = captured_points(context, row.reference, list(selected.values()))
    key = str(uuid4())
    context.resources.bindings[key] = binding_batches.BindingBatch(batch)
    return replace(row, binding_asset=key)


def captured_points(context: Recapture, reference: Any, points: Any) -> Any:
    handles, frames = surface_queries.inputs(
        context.engine, context.document, context.resources.meshes, [reference], context.cancel
    )
    _, records = point_attachments.capture(
        context.engine, handles, frames, points, cancel=context.cancel
    )
    return records


REGISTERED = (ChildScp(), PointDependent(), CurveDependent(), TissueGoalDependent())
