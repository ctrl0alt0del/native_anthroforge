"""An explicit current-shape edit and endpoint rebinding publish as one calculation result."""

from dataclasses import dataclass, replace
from typing import Any
from uuid import uuid4

from anthroforge.core.curve_engines import PolylineSettings
from anthroforge.core.entities import Attachment
from anthroforge.core.fibers import AttachedCurve, FiberBinding
from anthroforge.core.results import EvaluationResult
from anthroforge.native import attachment_fields, construction, curve_editing, path_editing, paths

from . import (
    attachment_assets,
    fiber_deformation,
    fiber_retention,
    fiber_supports,
    guide_bindings,
)
from .fiber_offset_evaluation import prepare as prepare_offsets
from .path_assets import PathAsset


@dataclass(frozen=True)
class EditGeometry:
    path: Any
    records: Any
    world: Any


def evaluate(
    engine: Any, item: AttachedCurve, resources: Any, document: Any,
    world: Any, cancel: int,
    propagation: str = "SMOOTH_SHAPE",
) -> Any:
    assert item.edit is not None
    path = resources.paths[item.edit.baseline]
    current = path if item.edit.frozen_baseline else resolved_opening(
        engine, document, resources, path.authored, world, cancel, propagation)
    return finish_edit(engine, document, resources, item, path.authored, world, cancel, current)


def finish_edit(
    engine: Any,
    document: Any,
    resources: Any,
    item: AttachedCurve,
    opening: Any,
    world: Any,
    cancel: int,
    current: Any,
) -> Any:
    item = prepare_offsets(engine, document, resources, item, world, cancel, current)
    opening = current.authored if item.edit and item.edit.offsets else opening
    path, records = edited_geometry(engine, current, opening, item, cancel)
    return recapture(engine, item, resources, document, EditGeometry(path, records, world), cancel)


def resolved_opening(
    engine: Any,
    document: Any,
    resources: Any,
    opening: Any,
    world: Any,
    cancel: int,
    propagation: str,
) -> Any:
    asset = resources.attachments[opening.attachment_asset]
    positions = fiber_deformation.resolve(
        engine, document, resources, opening, asset, cancel, propagation
    )
    return attachment_assets.evaluate(engine, opening, asset, positions, world, cancel)


def edited_geometry(engine: Any, current: Any, opening: Any, item: AttachedCurve, cancel: int) -> Any:
    if item.edit is not None and not item.edit.shape:
        return current.path, construction.curve_records(current.authored)
    if item.engine != "ROUTED" and item.engine == opening.engine:
        return path_editing.rebase(current.path, opening, item, cancel)
    # Routed constraints are authored points; their connecting path is solved after rebinding.
    settings = PolylineSettings() if item.engine == "ROUTED" else item.engine_settings
    definition = replace(item, engine_settings=settings)
    records = construction.resolved_curve(engine, definition)
    return paths.evaluate(engine, definition, cancel, records), records


def capture_request(item: AttachedCurve, path: Any, records: Any, world: Any) -> Any:
    assert item.edit is not None
    indices = {point.id: index for index, point in enumerate(item.points)}
    pins = [indices[b.point] for b in item.bindings]
    parents = [
        -1
        if b.attachment is not None
        and b.point in item.edit.rebind
        and b.capture_scope == "ANY_PARENT"
        else item.edit.candidates.index(b.reference)
        for b in item.bindings
    ]
    return attachment_fields.Capture(path, records, world, pins, parents)


def recapture(
    engine: Any,
    item: AttachedCurve,
    resources: Any,
    document: Any,
    geometry: EditGeometry,
    cancel: int,
    capture: Any = None,
) -> Any:
    assert item.edit is not None
    field, captures = (capture or capture_edit)(engine, item, resources, document, geometry, cancel)
    asset = fiber_retention.retain(item, field, captures)
    changed = edited_fiber(item, geometry.records, asset)
    changed = guide_bindings.with_landmarks(document, resources, changed)
    return PathAsset(geometry.path, changed), changed, asset


def capture_edit(
    engine: Any, item: AttachedCurve, resources: Any, document: Any, geometry: Any, cancel: int
) -> Any:
    assert item.edit is not None
    request = capture_request(item, geometry.path, geometry.records, geometry.world)
    args = engine, document, resources, item.edit.candidates, request, cancel
    return fiber_supports.capture(*args, item.support_policy)


def edited_fiber(item: AttachedCurve, records: Any, asset: Any) -> AttachedCurve:
    points = tuple(
        curve_editing.unpack(old, row) for old, row in zip(item.points, records, strict=True)
    )
    return replace(
        item,
        points=points,
        edit=None,
        attachment_asset=str(uuid4()),
        supports=asset.targets,
        bindings=captured_bindings(item, asset),
        result=EvaluationResult(),
    )


def captured_bindings(item: AttachedCurve, asset: Any) -> tuple[FiberBinding, ...]:
    indices = {point.id: index for index, point in enumerate(item.points)}
    return tuple(captured(binding, indices[binding.point], asset) for binding in item.bindings)


def captured(before: FiberBinding, index: int, asset: Any) -> FiberBinding:
    row = asset.field.path.count + index * 3
    target = asset.targets[asset.field.owners[row, 0]]
    binding = tuple(asset.field.bindings[row, 0])
    return replace(
        before,
        target=target.reference.target,
        role=target.reference.role,
        instance=target.reference.instance,
        material_asset=target.material_asset,
        attachment=Attachment(binding=binding),
    )
