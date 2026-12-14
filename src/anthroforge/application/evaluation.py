"""SCP calculations reserve complete output sets and publish coherent results."""

from dataclasses import replace
from functools import partial
from threading import Event
from typing import TYPE_CHECKING, Any

from anthroforge.core.document import Document
from anthroforge.core.entities import SCP, descendants
from anthroforge.core.jobs import Job
from anthroforge.core.results import Port
from anthroforge.native.attachments import ordered, propagate
from anthroforge.native.mesh import GeometryEngine, Mesh, NativeCancellation

from . import (
    dependencies,
    evaluation_batches,
    graph_hooks,
    joint_operations,
    scp_surface_parents,
    shortcut_attachment_evaluation,
    task_workloads,
)

if TYPE_CHECKING:
    from .session import Session

from .assets import Asset

Payload = tuple[Document, dict[str, Mesh], dict[str, Asset]]


def request(
    session: "Session",
    targets: set[str],
    recapture: set[str] | None = None,
    interactive: bool = False,
    queued_since: float | None = None,
) -> str:
    captures = captures_for(session.document, targets, recapture)
    targets, captures, pending = absorb_overlaps(session, targets, captures)
    queued = min((p for p in (queued_since, pending) if p is not None), default=None)
    jobs = [
        submit_batch(session, group, captures & group, interactive, queued)
        for group in evaluation_batches.groups(session.document, targets)
    ]
    return jobs[-1]


def submit_batch(
    session: "Session",
    targets: set[str],
    captures: set[str],
    interactive: bool,
    queued_since: float | None,
) -> str:
    job = create_job(session, targets, captures)
    job.interactive = interactive
    job.queued_since = queued_since
    return session.scheduler.submit(job)


def captures_for(document: Document, targets: set[str], requested: set[str] | None) -> set[str]:
    return set(requested or ()) | {
        e.id for e in document.entities if e.id in targets and e.status == "edited"
    }


def configure_job(session: "Session", job: Job, targets: set[str], captures: set[str]) -> None:
    job.cancel = NativeCancellation(session.engine)
    job.priority = session.priority(targets)
    job.captures = frozenset(captures)
    job.retry = lambda: request(session, targets, captures)
    job.kind = "attachments"
    job.workload = partial(task_workloads.attachments, session, targets, captures)
    job.publish_during_edit = job.restart_on_redo = job.restart_on_input_change = True
    job.inputs_key = partial(contract_key, targets=targets, captures=captures)
    job.renew_inputs = partial(renew_contract, targets=targets, captures=captures)
    job.renew_inputs(job, session.document)


def contract_key(document: Document, targets: set[str], captures: set[str]) -> tuple[Any, ...]:
    return (dependencies.graph(document),)


def renew_contract(job: Job, document: Document, targets: set[str], captures: set[str]) -> None:
    dependencies.contract(job, document, {Port(key, "pose") for key in targets})
    job.reads = frozenset(input_ids(document, targets))
    job.accepted_inputs_key = contract_key(document, targets, captures)


def payload(document: Document, assets: dict[str, Asset]) -> Payload:
    """The job's inputs: the document snapshot, asset meshes and the assets graph joints read."""
    return document, {key: asset.mesh for key, asset in assets.items()}, dict(assets)


def create_job(session: "Session", targets: set[str], captures: set[str]) -> Job:
    job = Job(
        "Update SCP attachments",
        frozenset(targets),
        lambda document: payload(document, session.assets),
        lambda payload, cancel: compute(session.engine, payload, targets, captures, cancel),
        lambda result: publish(session, result, targets, captures),
        key="attachments:" + ",".join(sorted(targets)),
    )
    configure_job(session, job, targets, captures)
    return job


def absorb_overlaps(
    session: "Session", targets: set[str], captures: set[str]
) -> tuple[set[str], set[str], float | None]:
    pending = []
    for job in session.scheduler.active_jobs:
        if job.active and job.key.startswith("attachments:") and targets.intersection(job.outputs):
            targets |= set(job.outputs)
            captures |= set(job.captures)
            if job.queued_since is not None:
                pending.append(job.queued_since)
            session.scheduler.cancel_job(job.id, obsolete=True, reason="dependency_changed")
    available = {item.id for item in session.document.entities}
    return targets & available, captures & available, min(pending, default=None)


def compute(
    engine: GeometryEngine,
    payload: Payload,
    targets: set[str],
    recaptures: set[str],
    cancel: Event,
) -> tuple[Document, list[SCP]]:
    document = payload[0]
    blocked = cyclic_targets(document, targets)
    entities = compute_poses(engine, payload, targets - blocked, recaptures - blocked, cancel)
    return document, cycle_failures(entities, blocked)


def compute_poses(
    engine: GeometryEngine,
    payload: Payload,
    targets: set[str],
    recaptures: set[str],
    cancel: Event,
) -> list[SCP]:
    document, _, assets = payload
    retained = shortcut_attachment_evaluation
    entities = retained.prepare(document, ordered(document.entities), targets)
    protected = retained.protected(document, targets)
    entities = captured(engine, document, entities, assets, recaptures - protected, cancel)
    return propagate_and_restore(engine, payload, entities, targets, cancel)


def captured(
    engine: GeometryEngine,
    document: Document,
    entities: list[SCP],
    assets: dict[str, Asset],
    recaptures: set[str],
    cancel: Event,
) -> list[SCP]:
    """Captures against the hooked graphs; the stored constructions stay authored."""
    frames = scp_surface_parents.reflections(document, recaptures)
    hooked = graph_hooks.hooked_all(engine, document, entities, assets)
    result = capture_all(engine, hooked, assets, recaptures, cancel, frames)
    return graph_hooks.authored(result, entities)


def propagate_and_restore(
    engine: GeometryEngine,
    payload: Payload,
    entities: list[SCP],
    targets: set[str],
    cancel: Event,
) -> list[SCP]:
    document = payload[0]
    if document.attachments_enabled:
        frames = scp_surface_parents.reflections(document, targets)
        entities = hooked_propagation(engine, payload, entities, targets, cancel, frames)
    return shortcut_attachment_evaluation.restore(document, entities, targets)


def hooked_propagation(
    engine: GeometryEngine,
    payload: Payload,
    entities: list[SCP],
    active: set[str],
    cancel: Event,
    frames: Any,
) -> list[SCP]:
    """Propagates the hooked graphs, so joints and pose receipts read the hooks' motion, then
    gives every SCP its authored construction back."""
    document, meshes, assets = payload
    hooked = graph_hooks.hooked_all(engine, document, entities, assets)
    joints = partial(joint_operations.inputs, engine, hooked, assets, cancel=cancel)
    result = propagate(engine, hooked, meshes, active, cancel, frames, joints)
    return graph_hooks.authored(result, entities)


def cyclic_targets(document: Document, targets: set[str]) -> set[str]:
    blocked = dependencies.blocked(dependencies.graph(document))
    return {key for key in targets if Port(key, "pose") in blocked}


def cycle_failures(entities: list[SCP], blocked: set[str]) -> list[SCP]:
    return [
        replace(e, status="failed", error="Cyclic pose dependency; last accepted pose retained.")
        if e.id in blocked
        else e
        for e in entities
    ]


def capture_all(
    engine: GeometryEngine,
    entities: list[SCP],
    assets: dict[str, Asset],
    recaptures: set[str],
    cancel: Event,
    reflections: Any = None,
) -> list[SCP]:
    lookup, frames = {item.id: item for item in entities}, reflections or {}
    for index in capture_indices(entities, recaptures, cancel):
        item = entities[index]
        args = engine, item, lookup[item.parent], assets
        entities[index] = capture_safely(*args, getattr(cancel, "handle", 0), frames.get(item.id))
    return entities


def capture_indices(entities: list[SCP], recaptures: set[str], cancel: Event) -> Any:
    for index, item in enumerate(entities):
        if cancel.is_set():
            break
        if item.id in recaptures and item.parent:
            yield index


def capture_safely(
    engine: GeometryEngine,
    item: SCP,
    parent: SCP,
    assets: dict[str, Asset],
    cancel: int = 0,
    reflection: Any = None,
) -> SCP:
    try:
        parent = capture_parent(item, parent)
        captured = joint_operations.capture_child(engine, item, parent, assets, cancel, reflection)
        return replace(captured, status="ready", error="", capture_parent_matrix=())
    except ValueError as error:
        return replace(item, status="failed", error=str(error))


def capture_parent(item: SCP, parent: SCP) -> SCP:
    if item.capture_parent_matrix:
        return replace(
            parent, matrix=item.capture_parent_matrix, geometry_offset=item.capture_parent_offset
        )
    return parent


def input_ids(document: Document, targets: set[str]) -> set[str]:
    result = set(targets)
    for entity_id in tuple(targets):
        parent = document.entity(entity_id).parent
        while parent:
            result.add(parent)
            parent = document.entity(parent).parent
    return result


def publish(
    session: "Session", result: tuple[Document, list[SCP]], targets: set[str], captures: set[str]
) -> None:
    source, entities = result
    validate_inputs(session, source, targets, captures)
    changed = {item.id: merge_result(session, item) for item in entities if item.id in targets}
    if any(item != session.document.entity(key) for key, item in changed.items()):
        session.replace_entities(changed, authored=False)
    publish_pose_dependents(session, source, changed)
    failed = [item for item in changed.values() if item.status == "failed"]
    if failed:
        raise ValueError("; ".join(f"{item.name}: {item.error}" for item in failed))


def publish_pose_dependents(session: "Session", source: Document, changed: dict[str, SCP]) -> None:
    from .dependencies import Port
    from .dependent_tasks import changed as changed_outputs

    seeds = {
        Port(key, "pose")
        for key, item in changed.items()
        if item.matrix != source.entity(key).matrix
    }
    changed_outputs(session, seeds)


def merge_result(session: "Session", item: SCP) -> SCP:
    current = session.document.entity(item.id)
    result = replace(
        current,
        matrix=item.matrix,
        geometry_offset=item.geometry_offset,
        attachment=item.attachment,
        joint=item.joint,
        status=item.status,
        error=item.error,
        capture_parent_matrix=item.capture_parent_matrix,
        capture_parent_offset=item.capture_parent_offset,
        pose_receipt=item.pose_receipt,
    )
    return replace(result, result_generation=current.result_generation + int(result != current))


def validate_inputs(
    session: "Session", source: Document, targets: set[str], captures: set[str]
) -> None:
    from .construction_policy import revisions

    ports = dependencies.closure(dependencies.graph(source), {Port(key, "pose") for key in targets})
    if revisions(source, ports) != revisions(session.document, ports):
        raise ValueError("Attachment inputs changed before publication.")


def affected(document: Document, entity_id: str) -> set[str]:
    return descendants(document.entities, entity_id)
