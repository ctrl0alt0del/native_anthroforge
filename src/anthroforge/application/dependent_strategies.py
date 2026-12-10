"""Registered reconciliation strategies, one per dependent type (AF-45).

A child SCP is no dependent: it follows its parent through a graph joint or the parent's origin
and never needs a rebind (SCP surface attachment left in 0.5.2, stage D part 3). A Point no longer
attaches to a surface either (part 5): it lies on a guide layer or nowhere.
"""

from dataclasses import replace
from typing import Any
from uuid import uuid4

from anthroforge.core.attachment_references import targets
from anthroforge.core.fibers import AttachedCurve
from anthroforge.core.tissues import TissueVCP
from anthroforge.native import binding_batches, point_attachments

from . import (
    replacement_bindings,
    surface_queries,
)
from .reconciliation import Recapture, Trigger


def unchanged_surface(triggers: frozenset[Trigger]) -> bool:
    return Trigger.SURFACE_TOPOLOGY_CHANGED not in triggers


class SurfaceDependent:
    """A dependent bound to surface material of the objects `targets` names."""

    def parents(self, item: Any) -> frozenset[str]:
        return targets(item)

    def follows(self, item: Any, triggers: frozenset[Trigger]) -> bool:
        return unchanged_surface(triggers)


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


REGISTERED = (CurveDependent(), TissueGoalDependent())
