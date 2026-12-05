"""Async bind capture belongs to its initiating undo action; source points remain unchanged."""

from dataclasses import dataclass, fields, replace
from functools import partial
from typing import TYPE_CHECKING, Any

from anthroforge.core.entities import Attachment
from anthroforge.core.jobs import Job
from anthroforge.core.points import AttachedPoint, Point
from anthroforge.core.results import Port
from anthroforge.core.scheduling import Workload
from anthroforge.core.surface_references import SurfaceBinding, SurfaceReference
from anthroforge.native import point_attachments
from anthroforge.native.mesh import NativeCancellation

from . import (
    attachment_defaults,
    authored_jobs,
    dependencies,
    object_revisions,
    point_evaluation,
    surface_providers,
    surface_queries,
)
from .construction_policy import revisions
from .evaluation_results import accepted_result

if TYPE_CHECKING:
    from .session import Session


@dataclass(frozen=True)
class Capture:
    source: str
    identity: str
    reference: SurfaceReference | None
    name: str
    position: tuple[float, ...] = ()


def create(session: Any, item: Point, parent: str, role: str, name: str) -> dict[str, str]:
    if not parent and role not in ("", "SCP_GEOMETRY"):
        raise ValueError("Choose an explicit parent for a Tissue surface role.")
    ref = (
        surface_providers.normalize(session.document, requested_parent(session, parent, role))
        if parent
        else None
    )
    if ref is None:
        attachment_defaults.candidates(session.document)
    spec = Capture(item.id, item.id, ref, name)
    job = authored_jobs.begin(session, partial(enqueue, session, spec))
    return dict(object_id=spec.identity, job_id=job)


def rebind(session: Any, item: AttachedPoint, parent: str, role: str, position: Any) -> str:
    ref = requested_parent(session, parent, role)
    location = tuple(position) if position is not None else ()
    spec = Capture(item.id, item.id, ref, item.name, location)
    return authored_jobs.begin(session, partial(enqueue, session, spec))


def requested_parent(session: Any, parent: str, role: str) -> SurfaceReference:
    from .mirror_surfaces import from_identity

    ref = from_identity(session.document, parent)
    return surface_providers.normalize(session.document, replace(ref, role=role or ref.role))


def inputs(document: Any, spec: Capture) -> set[Port]:
    from anthroforge.core.object_outputs import output

    source = document.object(spec.source)
    seeds = {Port(spec.source, output(source)), Port(spec.source, "pose")}
    seeds |= surface_providers.ports(document, targets(document, spec))
    return dependencies.closure(dependencies.graph(document), seeds)


def targets(document: Any, spec: Capture) -> tuple[SurfaceReference, ...]:
    return (spec.reference,) if spec.reference else attachment_defaults.candidates(document)


def enqueue(session: "Session", spec: Capture, origin: int) -> str:
    job = make_job(session, spec, origin)
    job.cancel = NativeCancellation(session.engine)
    job.restart_on_input_change = True
    job.retry = partial(enqueue, session, spec, origin)
    job.observes = frozenset(inputs(session.document, spec))
    job.reads = frozenset(port.owner for port in job.observes)
    job.provides = frozenset((Port(spec.identity, "binding"),))
    job.prerequisites = job.observes - job.provides
    job.workload = lambda document: Workload(affected=1, candidates=1, entities=1)
    return session.scheduler.submit(job)


def make_job(session: Any, spec: Capture, origin: int) -> Job:
    return Job(
        "Bind " + spec.name,
        frozenset((spec.identity,)),
        lambda document: (document, session.resources.snapshot()),
        partial(compute, session, spec),
        partial(publish, session, spec, origin),
        key="anchor_capture:" + spec.identity,
        kind="anchor_capture",
    )


def compute(session: Any, spec: Capture, payload: Any, cancel: Any) -> Any:
    document, resources = payload
    item = document.object(spec.source)
    world = spec.position or point_evaluation.position(session.engine, document, item)
    reference = (
        spec.reference
        or attachment_defaults.nearest(session.engine, document, resources, [world], cancel.handle)[
            0
        ]
    )
    binding, frame = bind_point(
        session.engine, document, resources.meshes, reference, world, cancel.handle
    )
    return document, point_evaluation.with_frame(copied(item, spec, binding), frame)


def bind_point(
    engine: Any, document: Any, meshes: Any, reference: Any, world: Any, cancel: int
) -> Any:
    provider = surface_providers.get(engine, document, meshes, reference)
    query = surface_queries.prepare(
        document, meshes, provider, surface_queries.Mode.CONFIRMED, cancel
    )
    return capture_binding(engine, provider, world, cancel, query)


def capture_binding(engine: Any, provider: Any, world: Any, cancel: int, query: Any) -> Any:
    surfaces = ([query.mesh.handle], [provider.frame])
    targets, records = point_attachments.capture(engine, *surfaces, [world], cancel=cancel)
    attachment = Attachment(child_mode="OBJECT_ORIGIN", binding=tuple(records[0].tolist()))
    binding = SurfaceBinding(provider.reference, attachment, material_asset=provider.asset_id)
    from anthroforge.native import surface_poses
    frame = surface_poses.resolve(query.mesh.array(0), records, cancel, provider.frame)[0].reshape(16)
    return binding, frame


def copied(item: Point, spec: Capture, binding: SurfaceBinding) -> AttachedPoint:
    state = {f.name: getattr(item, f.name) for f in fields(Point)}
    state.update(id=spec.identity, name=spec.name, guide=None)
    return AttachedPoint(**state, binding=binding)


def publish(session: Any, spec: Capture, origin: int, payload: Any) -> None:
    document, item = payload
    ports = inputs(document, spec)
    if revisions(document, ports) != revisions(session.document, ports):
        raise ValueError("Anchor capture inputs changed before publication.")
    result = accepted_result(document, item, ports, "")
    proof = authored_jobs.Capture(result.inputs, partial(enqueue, session, spec, origin))
    authored_jobs.publish(session, origin, partial(merge, item=replace(item, result=result)), proof)
    from .output_tasks import propagate

    propagate(session, {Port(item.id, "binding")})


def merge(document: Any, item: AttachedPoint) -> Any:
    if item.id not in document.registry.records:
        return authored_jobs.append_object(document, item)
    before = document.object(item.id)
    updated = object_revisions.authored(before, item)
    updated = replace(updated, result=replace(updated.result, authored_revision=updated.construction_revision))
    return replace(
        document, objects=tuple(updated if o.id == item.id else o for o in document.objects)
    )
