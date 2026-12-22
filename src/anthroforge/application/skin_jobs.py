"""All skin stages share reservations, dispatch capture, publication and authored undo."""

import json
from dataclasses import replace
from functools import partial
from typing import Any
from uuid import uuid4

from anthroforge.core.jobs import Job, ObsoleteInputs
from anthroforge.core.preferences import validate_cache_slots
from anthroforge.core.results import Port
from anthroforge.core.skin import SkinStage
from anthroforge.core.skin_draft import AppliedDraftConfiguration
from anthroforge.native.mesh import NativeCancellation

from . import (
    authored_jobs,
    dependencies,
    skin_checkpoint_assets,
    skin_job_intents,
    skin_stages,
    skin_workloads,
)
from .assets import Asset
from .construction_policy import revisions
from .skin_draft_build import CheckpointFailure
from .skin_results import IncompleteBuild


def build(session: Any, stage: str = "construction", contact_cache_slots: int | None = None) -> str:
    if not stage.startswith("layer_") and stage not in skin_stages.POLICIES:
        raise ValueError("Unknown skin build stage.")
    if not stage.startswith("layer_"):
        session.skin_status.require("build" if stage == "construction" else stage)
    intent = skin_job_intents.capture(session, stage)
    if contact_cache_slots is not None:
        validate_cache_slots(contact_cache_slots)
        intent = replace(intent, contact_cache_slots=contact_cache_slots)
    session.skin_pipeline.explicit(stage)
    return authored_jobs.begin(session, partial(enqueue_requested, session, stage, intent=intent))


def enqueue_requested(session: Any, stage: str, origin: int, intent: Any) -> str:
    from . import guide_layers

    doc = intent.project(session.document)
    if stage in ("construction", "envelope", "topology", "reference"):
        for row in doc.guiding_surface.layers:
            if not guide_layers.current(doc, session.resources, row.id):
                enqueue(session, "scp_guide" if row.enclosure else row.output, origin, intent)
                if row.enclosure:
                    break
    return enqueue(session, stage, origin, intent)


def enqueue(session: Any, stage: str, origin: int, intent: Any = None) -> str:
    intent = intent or skin_job_intents.capture(session, stage)
    intent = replace(intent, epoch=session.skin_pipeline.epoch)
    job = make_job(session, stage, origin, intent)
    job.cancel = NativeCancellation(session.engine)
    job.retry = retry_callback(session, stage, origin, intent)
    job.restart_on_input_change = not intent.automatic
    job.user_cancelable = not (intent.automatic and (stage.startswith("layer_") or stage in ("envelope", "scp_guide")))
    job.cleanup = partial(session.skin_pipeline.completed, job, intent)
    configure(job, session, stage, intent)
    return str(session.scheduler.submit(job))


def configure(job: Job, session: Any, stage: str, intent: Any) -> None:
    policy = skin_stages.policy(stage)
    outputs = {Port(str(session.document.id), "skin_" + name) for name in policy.outputs}
    inputs = partial(skin_job_intents.inputs, intent, policy)
    dependencies.renewable_contract(job, session.document, outputs, inputs)
    job.renew_inputs = partial(renew, inputs=inputs)
    job.renew_inputs(job, session.document)


def renew(job: Job, document: Any, inputs: Any) -> None:
    dependencies.renew(job, document, job.provides, inputs)
    job.prerequisites = job.observes


def retry_callback(session: Any, stage: str, origin: int, intent: Any) -> Any:
    if stage.startswith("layer_"):
        return partial(retry_layer, session, stage, origin, intent)
    if intent.automatic:
        return session.skin_pipeline.retry
    return partial(enqueue, session, stage, origin, intent)


def retry_layer(session, stage, origin, intent):
    from . import guide_layers

    # Retrying a displacement must never redirect the request to a skeletal rebuild.
    doc = intent.project(session.document)
    target = stage.removeprefix("layer_")
    guide_layers.require_predecessor(doc, session.resources, target)
    return enqueue(session, stage, origin, intent)


def make_job(session: Any, stage: str, origin: int, intent: Any) -> Job:
    return Job(
        job_title(stage, intent),
        frozenset((str(session.document.id),)),
        partial(skin_job_intents.prepare, session, intent, stage),
        partial(compute, session.engine, stage, intent),
        partial(publish, session, stage, origin, intent),
        key="skin-" + stage,
        kind="skin_envelope" if stage.startswith("layer_") else "skin_" + stage,
        workload=partial(skin_workloads.for_job, session.resources, stage, intent),
    )


def job_title(stage: str, intent: Any) -> str:
    if stage == "scp_guide" and intent.operation == "transport":
        return "Resolve skeletal guide attachments"
    return skin_stages.policy(stage).title


def compute(engine: Any, stage: str, intent: Any, payload: Any, cancel: Any) -> Any:
    document, resources, options = payload
    document = intent.project(document)
    reads = revisions(
        document, skin_job_intents.inputs(intent, skin_stages.policy(stage), document)
    )
    try:
        outputs = compute_outputs(engine, stage, intent, document, resources, cancel, options)
        return result_payload(document, outputs, reads)
    except IncompleteBuild as error:
        return result_payload(document, error.stages, reads, str(error))
    except CheckpointFailure as error:
        return document, {}, str(error), error.checkpoints, reads


def compute_outputs(engine: Any, stage: str, intent: Any, document: Any,
                    resources: Any, cancel: Any, options: Any) -> Any:
    if stage == "scp_guide" and intent.operation == "transport":
        from .guide_attachment_transport import evaluate

        return evaluate(engine, document, resources, cancel, options.scp_minimum_thickness,
                        options.guide_update, intent.transport)
    return skin_stages.policy(stage).compute(engine, document, resources, cancel, options)


def result_payload(document: Any, outputs: Any, reads: Any, error: str = "") -> Any:
    checkpoints = tuple(c for output in outputs.values() for c in output.checkpoints)
    return document, outputs, error, checkpoints, reads


def publish(session: Any, stage: str, origin: int, intent: Any, payload: Any) -> None:
    document, outputs, error, checkpoints, reads = payload
    skin_job_intents.require(session, intent, stage)
    policy = skin_stages.policy(stage)
    inputs = partial(skin_job_intents.inputs, intent, policy)
    current = intent.project(session.document)
    if reads != revisions(current, inputs(current)):
        raise ObsoleteInputs("Skin inputs changed before publication.")
    outputs = retained_outputs(document, outputs, error)
    stages = accepted_stages(document, outputs, reads)
    install(session, (stage, origin, intent), outputs, stages, reads, error, checkpoints)
    if error:
        raise ValueError(error)


def accepted_stages(document: Any, outputs: Any, reads: Any) -> Any:
    stages = {
        name: accepted_output(document, name, result, reads)
        for name, result in outputs.items()
    }
    if "envelope" in stages:
        stages["envelope"] = document.skin_stage("envelope")
    for parent, row in zip(document.guiding_surface.layers, document.guiding_surface.layers[1:],
        strict=False):
        stage = stages.get(row.output)
        if stage and stage.data == parent.stage.data:
            stages[row.output] = replace(stage, asset=parent.stage.asset)
    return linked_stages(document, stages)


def accepted_output(document: Any, name: str, result: Any, reads: Any) -> SkinStage:
    return replace(accepted(document, name, result.data.digest, reads),
                   mirror_assets=tuple(result.mirror_meshes), construction_generation=result.construction_generation,
                   attachment=result.attachment.digest if result.attachment else "")


def linked_stages(document: Any, stages: Any) -> Any:
    dependencies = {"envelope": ("scp_guide",), "topology": ("envelope",), "final": ("envelope",)}
    for name, sources in dependencies.items():
        if name not in stages or not any(source in stages for source in sources):
            continue
        reads = {(r.owner, r.output): r for r in stages[name].inputs}
        for source in sources:
            if source in stages:
                port = Port(str(document.id), "skin_" + source)
                reads[port.owner, port.output] = published_revision(document, port, stages[source])
        stages[name] = replace(stages[name], inputs=tuple(reads[key] for key in sorted(reads)))
    return stages


def published_revision(document: Any, port: Port, stage: SkinStage) -> Any:
    from anthroforge.core.results import ReadRevision

    membership = (document.guiding_surface.layers[-1].id,) if port.output == "skin_envelope" else ()
    return ReadRevision(port.owner, port.output, stage.authored_revision, stage.revision, membership)


def retained_outputs(document: Any, outputs: Any, error: str) -> Any:
    if error and document.skin.reference and "topology" in outputs:
        outputs = dict(outputs)
        outputs["pending_topology"] = outputs.pop("topology")
    return outputs


def install(
    session: Any, request: Any, outputs: Any, stages: Any, reads: Any, error: str, checkpoints: Any
) -> None:
    stage, origin, intent = request
    retain_resources(session, outputs, stages)
    for bundle in checkpoints:
        session.resources.skin[bundle.asset.digest] = bundle.asset
    proof = publication_proof(session, request, reads)
    applied = applied_configuration(intent, outputs.get("scp_guide"))
    results = dict(stages=stages, final=outputs.get("final"), error=error, applied=applied)
    update = checkpoint_update(session, outputs, stages, reads, error)
    merge_result = partial(merge, **results, checkpoints=checkpoints, update=update)
    previous = session.document
    authored_jobs.publish(session, origin, merge_result, proof)
    notify_guide_dependents(session, previous, intent.automatic)


def checkpoint_update(session, outputs, stages, reads, error):
    from . import guide_instances, guide_retirement
    for name, result in outputs.items():
        if result.sequence:
            guide_instances.retain(session, result.sequence)
            rows = guide_instances.installed(result.sequence, reads, session.document.skin.revision)
            return partial(guide_retirement.change, resources=session.resources,
                           rows=rows, incomplete=bool(error))
        if name.startswith("layer_") and result.construction_generation and result.data:
            fields = json.loads(result.data.metadata).get("fields", ())
            if fields:
                members = tuple(f["key"] for f in fields)
                return partial(guide_retirement.publish_displacement, resources=session.resources,
                               target=name[6:], stage=stages[name], members=members)
    return None


def ready_guide_ports(doc, resources):
    from . import guide_layers

    ready = set()
    for i, row in enumerate(doc.guiding_surface.layers):
        if not guide_layers.valid_step(doc, resources, i, row):
            break
        ready.add(Port(str(doc.id), "skin_" + row.output))
    return ready


def notify_guide_dependents(session: Any, previous: Any, automatic: bool) -> None:
    from . import dependent_tasks

    doc = session.document
    old = {row.id: row.stage for row in previous.guiding_surface.layers}
    changed = {Port(str(doc.id), "skin_" + row.output) for row in doc.guiding_surface.layers
               if row.id not in old or row.stage.asset != old[row.id].asset}
    if changed:
        dependent_tasks.changed(session, changed)
    # Later skeletal batches may already have meshes while an intervening displacement is pending.
    ready = ready_guide_ports(doc, session.resources) - ready_guide_ports(previous, session.resources)
    if changed or ready:
        resume_guide_outputs(session, changed | ready, automatic)


def resume_guide_outputs(session, changed, automatic):
    from . import construction_policy, output_tasks

    if session._editing.key:
        return
    doc = session.document
    manual = automatic and doc.update_mode == "MANUAL" and session.skin_pipeline.transition
    modes = {"MANUAL"} if manual else {"ON_RELEASE", "LIVE"}
    ports = dependencies.after_publication(doc, changed)
    active = {p for job in session.scheduler.active_jobs for p in job.provides}
    affected = {p for p in ports - active if p.owner in doc.registry.records
                and construction_policy.mode(doc, p.owner) in modes
                and support_ready(session, p.owner)}
    output_tasks.schedule_outputs(session, affected, released=True, explicit=manual)


def support_ready(session, target):
    from anthroforge.core.tissues import TissueVCP

    from . import construction_tasks

    doc = session.document
    item = doc.object(target)
    source = doc.object(item.source) if isinstance(item, TissueVCP) else item
    return construction_tasks.support_ready(session, source)


def publication_proof(session: Any, request: Any, reads: Any) -> Any:
    stage, origin, intent = request
    retry = (
        partial(session.skin_pipeline.resume, stage, intent.configuration)
        if intent.automatic
        else retry_callback(session, stage, origin, intent)
    )
    return authored_jobs.Capture(reads, retry, projection=intent.project)


def retain_resources(session: Any, outputs: Any, stages: Any) -> None:
    for name, result in outputs.items():
        for key, mesh in result.mirror_meshes.items():
            session.assets[key] = Asset(mesh, "mirrored VCP", "", 1.0, False)
        session.assets[stages[name].asset] = Asset(result.mesh, "generated", "", 1.0, False)
        session.resources.skin[result.data.digest] = result.data
        if result.reference:
            session.resources.skin[result.reference.digest] = result.reference
        if result.attachment:
            session.resources.skin[result.attachment.digest] = result.attachment


def applied_configuration(intent: Any, envelope: Any) -> Any:
    if envelope is None:
        return None
    from .skin_evaluation import BUILDERS

    metadata = json.loads(envelope.data.metadata)
    version = metadata.get("builder_version", BUILDERS[intent.configuration.builder].version)
    return AppliedDraftConfiguration(intent.configuration, version)


def accepted(document: Any, name: str, data: str, reads: Any) -> SkinStage:
    return SkinStage(
        asset=str(uuid4()),
        data=data,
        revision=document.skin_stage(name).revision + 1,
        authored_revision=document.skin.revision,
        inputs=reads,
        pending=pending(document, reads),
    )


def pending(document: Any, reads: Any) -> tuple[str, ...]:
    owners = {read.owner for read in reads}
    return tuple(
        item.id
        for item in (*document.entities, *document.objects)
        if item.id in owners and item.result.status == "pending"
    )


def merge(
    document: Any, stages: Any, final: Any = None, error: str = "",
    applied: Any = None, checkpoints: Any = (), update: Any = None,
) -> Any:
    guide = update(document) if update else document.guiding_surface.published(stages)
    skin = merge_stages(document.skin, stages, error)
    guide = skin_checkpoint_assets.retained(guide, checkpoints)
    if applied is not None:
        prior = None if applied.configuration == guide.draft_settings.configuration() else guide.prior_passes
        guide = replace(guide, applied_draft=applied, migration_draft=None, prior_passes=prior)
    if final is not None and final.reference is not None:
        skin = completed_reference(skin, final, stages)
    return replace(document, skin=retain_pending_configuration(skin, guide), guiding_surface=guide)


def merge_stages(skin: Any, stages: Any, error: str) -> Any:
    from . import skin_avbd

    skeletal = "scp_guide" in stages
    stages = {
        name: value for name, value in stages.items()
        if name not in ("envelope", "scp_guide") and not name.startswith("layer_")
    }
    if not stages and not error:
        if skeletal and skin_avbd.worker_failure(skin.build_error):
            return replace(skin, build_error="")
        return skin
    stale = bool(skin.reference if "topology" in stages else skin.topology.asset)
    return replace(skin, **stages, construction_stale=stale, build_error=error)


def retain_pending_configuration(skin: Any, guide: Any) -> Any:
    applied = guide.applied_draft
    pending = bool(applied and guide.draft_settings.configuration() != applied.configuration)
    return replace(skin, construction_stale=skin.construction_stale or pending)


def completed_reference(skin: Any, final: Any, stages: Any) -> Any:
    topology = stages.get(
        "topology", skin.pending_topology if skin.pending_topology.asset else skin.topology
    )
    return replace(
        skin,
        reference=final.reference.digest,
        reference_sources=final.sources,
        topology=topology,
        pending_topology=SkinStage(),
        construction_stale=False,
        fits=tuple(replace(fit, stale=True) for fit in skin.fits),
    )
