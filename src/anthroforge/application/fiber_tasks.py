"""Fiber capture owns input snapshots and publishes within the initiating undo operation."""

from dataclasses import fields, replace
from functools import partial
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from anthroforge.core.construction import Curve
from anthroforge.core.entities import Attachment
from anthroforge.core.fibers import AttachedCurve, FiberBinding
from anthroforge.core.jobs import Job
from anthroforge.core.results import EvaluationResult, Port
from anthroforge.core.scheduling import Workload
from anthroforge.native import attachment_fields, construction
from anthroforge.native.mesh import NativeCancellation

from . import (
    attachment_assets,
    authored_jobs,
    curve_sources,
    dependencies,
    fiber_capture_intent,
    fiber_defaults,
    fiber_supports,
    guide_bindings,
    surface_providers,
)
from .attachment_candidates import eligible
from .construction_policy import revisions
from .consumed_paths import accepted
from .evaluation_results import matches
from .path_assets import PathAsset

if TYPE_CHECKING:
    from .fiber_operations import FiberCreation
    from .session import Session


def capture_targets(document: Any, spec: "FiberCreation") -> tuple[Any, ...]:
    return tuple(
        sorted(
            {
                ref
                for ref in eligible(document, spec.identities[spec.source])
                if ref.role == "GUIDE_LAYER"
            }
            | {b[1] for b in spec.bindings if b[1] is not None}
        )
    )


def inputs(document: Any, spec: "FiberCreation") -> set[Port]:
    source = dependencies.ports(document, Port(spec.source, "path")) | {Port(spec.source, "pose")}
    return source | surface_providers.ports(document, capture_targets(document, spec))


def enqueue(session: "Session", spec: "FiberCreation", origin: int) -> str:
    job = make_job(session, spec, origin)
    job.cancel = NativeCancellation(session.engine)
    job.restart_on_input_change = True
    job.retry = partial(enqueue, session, spec, origin)
    job.observes = frozenset(inputs(session.document, spec))
    job.reads = frozenset(port.owner for port in job.observes)
    job.provides = frozenset((Port(spec.identities[spec.source], "path"),))
    job.prerequisites = job.observes - job.provides
    job.workload = partial(workload, spec)
    return session.scheduler.submit(job)


def make_job(session: "Session", spec: "FiberCreation", origin: int) -> Job:
    return Job(
        "Bind " + spec.name,
        frozenset((spec.identities[spec.source],)),
        lambda document: (document, session.resources.snapshot()),
        partial(compute, session, spec),
        partial(publish, session, spec, origin),
        key="fiber:" + spec.identities[spec.source],
        kind="fiber_capture",
    )


def workload(spec: "FiberCreation", document: Any) -> Workload:
    curve = curve_sources.source(document, spec.source)
    return Workload(
        affected=1,
        entities=len(document.entities),
        candidates=len(curve.points) * max(1, curve.resolution),
    )


def path_workload(session: "Session", item: AttachedCurve, document: Any) -> Workload:
    asset = session.resources.attachments.get(item.attachment_asset)
    rows = len(asset.field.owners) if asset else len(item.points) * item.resolution
    targets = item.edit.candidates if item.edit else ()
    triangles = sum(
        surface_providers.triangle_count(document, session.assets, key) for key in targets
    )
    return Workload(affected=1, candidates=rows, entities=len(targets), triangles=triangles)


def capture(session: "Session", spec: "FiberCreation", document: Any, resources: Any) -> Any:
    item = curve_sources.source(document, spec.source)
    original = accepted(document, resources.paths, spec.source)
    targets = capture_targets(document, spec)
    indices = {point.id: index for index, point in enumerate(original.authored.points)}
    pins = [indices[row[0]] for row in spec.bindings]
    parents = [targets.index(row[1]) if row[1] is not None else -1 for row in spec.bindings]
    world = curve_sources.world(session.engine, document, item.id)
    records = construction.resolved_curve(session.engine, original.authored)
    request = attachment_fields.Capture(original.path, records, world, pins, parents)
    return item, original, targets, request


def compute(session: "Session", spec: "FiberCreation", payload: Any, cancel: Any) -> Any:
    document, resources = payload
    spec = fiber_capture_intent.resolve(document, resources, spec)
    item, original, targets, request = capture(session, spec, document, resources)
    spec = fiber_defaults.resolve(session.engine, spec, document, resources, request, cancel.handle)
    request = replace(request, parents=[targets.index(row[1]) for row in spec.bindings])
    field, captures = fiber_supports.capture(
        session.engine, document, resources, targets, request, cancel.handle
    )
    asset = attachment_assets.compact(field, captures)
    curve = attachment_source(item, original.authored)
    fiber = build_fiber(curve, replace(spec, attachment_asset=str(uuid4())), asset)
    fiber = guide_bindings.with_landmarks(document, resources, fiber)
    return document, fiber, PathAsset(original.path, replace(fiber, result=EvaluationResult())), asset


def attachment_source(item: Curve, accepted: Curve) -> Curve:
    current = replace(item, points=accepted.points)
    if current.engine == "PARAMETRIC":
        from .parametric_operations import authored_copy

        return replace(authored_copy(current), parametric_definition=current.engine_settings)
    return current


def build_fiber(curve: Curve, spec: "FiberCreation", asset: Any) -> AttachedCurve:
    indices = {point.id: index for index, point in enumerate(curve.points)}
    bindings = tuple(
        captured_binding(spec.identities[point], target, scope, indices, asset)
        for point, target, scope in spec.bindings
    )
    state = {field.name: getattr(curve, field.name) for field in fields(Curve)}
    state.update(
        name=spec.name,
        bindings=bindings,
        attachment_asset=spec.attachment_asset,
        supports=asset.targets,
    )
    return AttachedCurve(**state)


def captured_binding(point: str, target: Any, scope: str, indices: Any, asset: Any) -> FiberBinding:
    index = asset.field.path.count + 3 * indices[point]
    binding = tuple(asset.field.bindings[index, 0])
    capture = asset.targets[asset.field.owners[index, 0]]
    return FiberBinding(
        point,
        target.target,
        Attachment(binding=binding),
        scope,
        target.role,
        capture.material_asset,
        target.instance,
    )


def publish(session: "Session", spec: "FiberCreation", origin: int, payload: Any) -> None:
    source, item, path, attachment = payload
    ports = inputs(source, spec)
    if revisions(source, ports) != revisions(session.document, ports):
        raise ValueError("Fiber capture inputs changed before publication.")
    publish_ready(session, origin, payload, ports, partial(enqueue, session, spec, origin))


def publish_ready(session: Any, origin: int, payload: Any, ports: Any, restart: Any) -> None:
    source, item, path, attachment = payload
    key = str(uuid4())
    item = replace(
        item, result=EvaluationResult(key, 1, item.construction_revision, revisions(source, ports))
    )
    proof = authored_jobs.Capture(item.result.inputs, restart)
    authored_jobs.publish(session, origin, partial(merge, item=item), proof)
    session.resources.paths[key] = path
    session.resources.attachments[item.attachment_asset] = attachment
    from .output_tasks import propagate
    propagate(session, {Port(item.id, "path")})


def merge(document: Any, item: AttachedCurve) -> Any:
    if not all(surface_providers.exists(document, s.reference) for s in item.supports):
        return document
    if not matches(document, item.result):
        item = replace(item, result=EvaluationResult(status="pending"))
    if item.id in document.registry.authored:
        from .object_revisions import authored
        updated = authored(document.object(item.id), item)
        updated = replace(updated, result=replace(updated.result, authored_revision=updated.construction_revision))
        return replace(document, objects=tuple(updated if o.id == item.id else o for o in document.objects))
    return authored_jobs.append_object(document, item)
