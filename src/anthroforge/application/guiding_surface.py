"""Capture and inspect the document guide independently of tissue evaluation."""

from typing import Any

from anthroforge.core import skin_sources
from anthroforge.core.results import Port, ReadRevision

from . import dependencies, skin_capture, skin_inputs


def skeletal_sources(document: Any) -> tuple[skin_sources.Source, ...]:
    return tuple(row for row in skin_sources.candidates(document) if row.kind == "SCP")


def seed_requirement(document: Any, sources: Any, resources: Any) -> str:
    from . import guide_build_plan
    from .skin_jobs import pending

    if owners := pending(document, inputs(document)):
        return f"Waiting for {document.object(owners[0]).name} to finish evaluation."
    reason = collapsed_source(document, sources, resources)
    return reason or guide_build_plan.conflict(document, sources)


def collapsed_source(document: Any, sources: Any, resources: Any) -> str:
    from anthroforge.core.results import geometry_asset

    from .skeletal_volumes import has_surface

    for owner in dict.fromkeys(source.owner for source in sources):
        item = document.object(owner)
        asset = resources.meshes.get(geometry_asset(item))
        if asset and not has_surface(asset.mesh):
            return f"Waiting for {item.name} to form a surface. Continue editing the SCP."
    return ""


def inputs(document: Any) -> set[Port]:
    ports = {Port(str(document.id), "guide_scp_inputs")}
    for row in skeletal_sources(document):
        ports.update(skin_inputs.source_ports(row))
    return dependencies.closure(dependencies.graph(document), ports)


def signature(document: Any, port: Port) -> ReadRevision:
    config = document.guiding_surface.draft_settings.configuration()
    tree = tuple((e.id, e.parent, e.attachment) for e in document.entities)
    from anthroforge.core import guide_passes
    values = tuple(map(repr, (config, tree, skeletal_sources(document))))
    if passes := guide_passes.signature(document.guiding_surface):
        values += (repr(passes),)
    return ReadRevision(port.owner, port.output, 0, 0, values)


def capture(engine: Any, document: Any, resources: Any, cancel: int) -> Any:
    from .skin_avbd_capture import capture_rows

    rows = tuple(skin_capture.surface(engine, document, resources, s) for s in skeletal_sources(document))
    if not rows:
        raise ValueError("Add an SCP with evaluated geometry to build the guiding surface.")
    return capture_rows(engine, rows, cancel)


def current(document: Any, resources: Any) -> bool:
    from .skin_assessment import current as reads_current

    guide = document.guiding_surface
    from .guide_reconciliation import needs_full

    if any(needs_full(guide, row) for row in guide.layers):
        return False
    stage = next(r.stage for r in reversed(guide.layers) if r.enclosure)
    return not guide.incomplete and stage.asset in resources.meshes and reads_current(document,
        stage, inputs(document))


def prepare_consumers(session: Any, seeds: set[Port]) -> None:
    from .skin_builder_configuration import for_guide, projected

    doc = session.document
    guide = Port(str(doc.id), "skin_scp_guide")
    graph = dependencies.graph(doc)
    if session._editing.key or not any(p.owner != guide.owner for p in graph.consumers.get(guide, ())) or not seeds.intersection(graph.inputs.get(guide, ())):
        return
    if any(guide in job.provides for job in session.scheduler.active_jobs):
        return
    config = for_guide(doc.guiding_surface)
    candidate = projected(doc, config)
    if skeletal_sources(candidate) and not current(candidate, session.resources):
        session.skin_pipeline.request_scp(candidate, config)


def parameters(guide: Any) -> list[dict[str, Any]]:
    from anthroforge.core import enclosure_parameters

    from .skin_builder_configuration import decode

    return enclosure_parameters.inspect(decode(guide)) if guide.draft_settings.backend == "AVBD" else []


def stage_state(session: Any, name: str, ready: bool) -> dict[str, str]:
    runtime = session.skin_pipeline
    if job := next((j for j in runtime.active() if j.key == "skin-" + name), None):
        return dict(state=job.state, reason=job.label)
    if name == "scp_guide" and not ready:
        doc = session.document
        if reason := collapsed_source(doc, skeletal_sources(doc), session.resources):
            return dict(state="waiting", reason=reason)
    if runtime.failed_stage == name and not ready:
        return dict(state="failed", reason=runtime.reason)
    if name == "envelope" and not ready and (sources := session.skin_status.pipeline_inputs().sources).reason:
        return dict(state=str(sources.condition), reason=sources.reason)
    reason = runtime.reason if name == "scp_guide" and not ready else ""
    return dict(state="current" if ready else "waiting", reason=reason)


def states(session: Any) -> dict[str, Any]:
    from .skin_builder_configuration import for_guide, projected

    document = projected(session.document, for_guide(session.document.guiding_surface))
    from . import guide_layers, guide_repair
    guide = document.guiding_surface
    rows, valid = [], True
    for i, row in enumerate(guide.layers):
        valid = valid and guide_layers.valid_step(document, session.resources, i, row)
        rows.append(guide_layers.describe(session, document, row, i, valid))
    return dict(reconciliation=guide.reconciliation, active=guide.active, checkpoints=rows, orphans=guide_repair.describe(document),
                review=guide_repair.status(session), incomplete=guide.incomplete,
                    terminal=guide.layers[-1].id)


def inspect(session: Any) -> dict[str, Any]:
    document = session.document
    guide = document.guiding_surface
    return dict(id=str(document.id) + "/guide", parameters=parameters(guide)) | states(session)
