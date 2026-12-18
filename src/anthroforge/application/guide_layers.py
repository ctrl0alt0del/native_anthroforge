"""Address and schedule one generation of the cumulative guide at a time."""

from dataclasses import replace
from functools import lru_cache
from typing import Any

from anthroforge.core import guide_support, skin_sources
from anthroforge.core.guide_clearance import DISPLACEMENT_VERSION
from anthroforge.core.results import Port, ReadRevision
from anthroforge.core.skin_pipeline import Condition

from . import dependencies, guiding_surface, skin_assessment, skin_inputs


def parent(doc: Any, target: str) -> Any:
    guide = doc.guiding_surface
    index = guide.index(target)
    if not index:
        raise ValueError("The skeletal guide has no supporting layer.")
    return guide.layers[index - 1]


def tissues(doc: Any, support: str) -> tuple[Any, ...]:
    sources = skin_sources.contributors(doc)
    return tuple(s for s in sources if s.kind == "TISSUE" and s.owner not in doc._excluded_tissues and guide_support.support(doc, doc.object(s.owner)) == support)


def resume_previous_displacement(session: Any) -> None:
    import json

    legacy = stale_material_cuts(session)
    for layer in session.document.guiding_surface.layers[1:]:
        data = session.resources.skin.get(layer.stage.data)
        metadata = json.loads(data.metadata) if data else {}
        previous = metadata.get("displacement_version") != DISPLACEMENT_VERSION
        if layer.id in legacy or (metadata.get("kind") == "raised_guide" and previous):
            session.skin_pipeline.restored()
            session.skin_pipeline.synchronize()
            return


def stale_material_cuts(session: Any) -> set[str]:
    from anthroforge.core.tissues import TissueVCP

    from .guide_contributions import empty_material_cut

    doc = session.document
    supports = {guide_support.support(doc, item) for item in doc.objects
                if isinstance(item, TissueVCP) and empty_material_cut(item, session.resources)}
    return {layer.id for layer in doc.guiding_surface.layers[1:]
            if parent(doc, layer.id).id in supports and not current(doc, session.resources, layer.id)}


def membership(doc: Any, port: Port) -> ReadRevision:
    support = parent(doc, port.output.removeprefix("guide_members_")).id
    sources = tissues(doc, support)
    version = ("reflected_nearest_v2",) if any(s.instance for s in sources) else ()
    policy = (DISPLACEMENT_VERSION,) if sources else ()
    values = (support, *policy, *version, *(repr(s) for s in sources))
    return ReadRevision(port.owner, port.output, 0, 0, values)


def inputs(doc: Any, target: str) -> set[Port]:
    row = doc.guiding_surface.layer(target)
    if row.enclosure:
        return skeletal_inputs(doc, row)
    support = parent(doc, target).id
    ports = {guide_support.port(doc, support), Port(str(doc.id), "guide_members_" + target)}
    for source in tissues(doc, support):
        ports.update(skin_inputs.source_ports(source))
    return dependencies.closure(dependencies.graph(doc), ports)


def skeletal_inputs(doc, row):
    from .skin_avbd_capture import identity

    terminal = next(r for r in reversed(doc.guiding_surface.layers) if r.enclosure)
    if not row.sources or row.id == terminal.id:
        return guiding_surface.inputs(doc)
    selected = set(row.sources)
    sources = [s for s in guiding_surface.skeletal_sources(doc) if identity(s) in selected]
    if len(sources) != len(selected):
        return guiding_surface.inputs(doc)
    ports = set().union(*(skin_inputs.source_ports(s) for s in sources))
    return dependencies.closure(dependencies.graph(doc), ports)


def current(doc: Any, resources: Any, layer: str) -> bool:
    if not layer or any(o.id == layer for o in doc.guiding_surface.orphans):
        return False
    rows = doc.guiding_surface.layers[:doc.guiding_surface.index(layer) + 1]
    return all(valid_step(doc, resources, i, row) for i, row in enumerate(rows))


def valid_step(doc, resources, i, row):
    from .guide_reconciliation import needs_full

    if needs_full(doc.guiding_surface, row):
        return False
    if i and row.action and row.predecessor != doc.guiding_surface.layers[i-1].id:
        return False
    if row.stage.asset not in resources.meshes or row.stage.data not in resources.skin:
        return False
    return skin_assessment.current(doc, row.stage, inputs(doc, row.id))


def next_step(doc, resources):
    rows = doc.guiding_surface.layers
    start = 0 if rows[0].prefix else 1
    for i, row in enumerate(rows[start:], start):
        if not valid_step(doc, resources, i, row):
            return row
    return None


def request_peers(runtime, doc, config, row):
    if not ready_peers(runtime, doc, row):
        return
    if runtime.repair == row.output:
        runtime.repair = ""
    runtime.dispatch(row.output, config)


def pending_build(session: Any, layer: str) -> Any:
    guide = session.document.guiding_surface
    if not layer:
        return None
    parents = guide.layers[:guide.index(layer) + 1]
    keys = {"skin-" + row.output for row in parents}
    if parents[-1].prefix and current(session.document, session.resources, layer):
        keys.discard("skin-scp_guide")
    return next((job for job in session.skin_pipeline.active() if job.key in keys), None)


def pending_removal(doc, layer):
    from .skin_builder_configuration import decode

    guide = doc.guiding_surface
    batches = {"batch/" + b.id for b in decode(guide, "AVBD").batches if b.members}
    passes = {"pass/" + p.id for p in guide.combined_passes}
    for row in guide.layers[:guide.index(layer)+1]:
        if row.action.startswith("batch/") and row.action not in batches:
            return True
        if row.action.startswith("pass/") and row.action not in passes:
            return True
    return False


def require_assignable(document, resources, layer):
    if not layer or not current(document, resources, layer):
        raise ValueError("Select a current checkpoint before drawing.")
    if pending_removal(document, layer):
        raise ValueError("This checkpoint is pending removal. Choose an unaffected checkpoint.")


def require_hit(session: Any, layer: str) -> None:
    require_assignable(session.document, session.resources, layer)
    if pending_build(session, layer) is not None:
        raise ValueError("Wait for the supporting checkpoint to finish rebuilding.")


def select(session: Any, layer: str) -> None:
    guide = session.document.guiding_surface
    guide.index(layer)
    if guide.active != layer:
        session.guide_paint.clear()
        session.replace_document(guiding_surface=replace(guide, active=layer))


def build_terminal(session: Any) -> str:
    from . import skin_jobs

    row = session.document.guiding_surface.layers[-1]
    if row.enclosure:
        return skin_jobs.build(session, "scp_guide")
    return build(session, row.id)


def require_predecessor(doc, resources, layer):
    support = parent(doc, layer)
    if not current(doc, resources, support.id):
        raise ValueError(f"Rebuild the preceding checkpoint first ({label(doc, support)}).")


def build(session: Any, layer: str, contact_cache_slots: int | None = None) -> str:
    from . import skin_jobs

    doc = session.document
    row = doc.guiding_surface.layer(layer)
    if row.enclosure:
        return skin_jobs.build(session, "scp_guide", contact_cache_slots, target=layer)
    require_predecessor(doc, session.resources, layer)
    if contact_cache_slots is not None:
        raise ValueError("The contact cache applies to the skeletal guide.")
    return skin_jobs.build(session, doc.guiding_surface.layer(layer).output, contact_cache_slots)


def describe(session, doc, row, number, ready=None):
    if ready is None:
        ready = current(doc, session.resources, row.id)
    from .guide_reconciliation import description
    state = checkpoint_state(session, row, ready) | description(row)
    data = session.resources.skin.get(row.stage.data)
    shared = number > 0 and doc.guiding_surface.layers[number - 1].stage.data == row.stage.data
    warnings = layer_warnings(data.metadata) if data and not shared else ()
    ready = ready and state["state"] == "current"
    pending = pending_removal(session.document, row.id)
    kind = row.kind if row.id != 'root' else 'SKELETAL'
    return dict(id=row.id, number=number, current=ready, warnings=warnings, asset=row.stage.asset,
                revision=row.stage.revision, label=label(doc, row), kind=kind, action=row.action,
                predecessor=row.predecessor, physical=row.count, members=row.sources,
                assignable=ready and not pending, pending_removal=pending) | state


def label(doc, row):
    from anthroforge.core.mirroring import source

    from .skin_builder_configuration import decode

    if not row.enclosure:
        return f"Tissue displacement ({len(row.sources)})"
    if row.action.startswith("batch/"):
        batches = decode(doc.guiding_surface, "AVBD").batches
        return next((b.label for b in batches if row.action == "batch/"+b.id), "Removed batch")
    if row.action.startswith("pass/"):
        passes = doc.guiding_surface.combined_passes
        return next((p.label for p in passes if row.action == "pass/"+p.id), "Combined hull")
    item = doc.registry.records.get(source(row.sources[-1])) if row.sources else None
    return item.name if item else "Skeletal guide"


@lru_cache(maxsize=16)
def layer_warnings(metadata: bytes) -> Any:
    import json

    return json.loads(metadata).get("audit", {}).get("peer_overlaps", ())


def choose(session, checkpoint):
    select(session, checkpoint)


def rebuild(session, checkpoint, contact_cache_slots=None):
    return build(session, checkpoint, contact_cache_slots)


def ready_peers(runtime, doc, row):
    for source in tissues(doc, parent(doc, row.id).id):
        state = skin_assessment.source(doc.object(source.owner), runtime.session.resources)
        if state.condition != Condition.READY:
            runtime.reason, runtime.desired = state.reason, state.condition == Condition.WAITING
            return False
    return True


def checkpoint_state(session, row, ready):
    from .skin_pipeline import blocked_restart

    if not ready and row.enclosure and blocked_restart(session.document):
        return dict(state="paused", reason="Pose retained. Rebuild to restart the later steps.")
    state = guiding_surface.stage_state(session, row.output, ready)
    if not ready and row.enclosure and row.prefix:
        return guiding_surface.stage_state(session, "scp_guide", False)
    return state
