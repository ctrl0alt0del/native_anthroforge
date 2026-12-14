"""Address and schedule one generation of the cumulative guide at a time."""

from dataclasses import replace
from functools import lru_cache
from typing import Any

from anthroforge.core import guide_support, skin_sources
from anthroforge.core.guide_clearance import DISPLACEMENT_VERSION
from anthroforge.core.guiding_surface import ROOT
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
    if target == ROOT:
        return guiding_surface.inputs(doc)
    support = parent(doc, target).id
    ports = {guide_support.port(doc, support), Port(str(doc.id), "guide_members_" + target)}
    for source in tissues(doc, support):
        ports.update(skin_inputs.source_ports(source))
    return dependencies.closure(dependencies.graph(doc), ports)


def current(doc: Any, resources: Any, layer: str) -> bool:
    for row in doc.guiding_surface.layers[:doc.guiding_surface.index(layer) + 1]:
        if row.stage.asset not in resources.meshes or row.stage.data not in resources.skin:
            return False
        if not skin_assessment.current(doc, row.stage, inputs(doc, row.id)):
            return False
    return True


def request_next(runtime: Any, doc: Any, config: Any) -> bool:
    for row in doc.guiding_surface.layers[1:]:
        if current(doc, runtime.session.resources, row.id):
            continue
        for source in tissues(doc, parent(doc, row.id).id):
            state = skin_assessment.source(doc.object(source.owner), runtime.session.resources)
            if state.condition != Condition.READY:
                runtime.reason, runtime.desired = state.reason, state.condition == Condition.WAITING
                return True
        if runtime.repair == row.output:
            runtime.repair = ""
        runtime.dispatch(row.output, config)
        return True
    return False


def pending_build(session: Any, layer: str) -> Any:
    guide = session.document.guiding_surface
    parents = guide.layers[:guide.index(layer) + 1]
    keys = {"skin-" + row.output for row in parents}
    return next((job for job in session.skin_pipeline.active() if job.key in keys), None)


def require_hit(session: Any, layer: str) -> None:
    if pending_build(session, layer) is not None:
        raise ValueError("Wait for the supporting guide layer to finish rebuilding.")


def select(session: Any, layer: str) -> None:
    guide = session.document.guiding_surface
    guide.layer(layer)
    if guide.active != layer:
        session.guide_paint.clear()
        session.replace_document(guiding_surface=replace(guide, active=layer))


def build_terminal(session: Any) -> str:
    return build(session, session.document.guiding_surface.layers[-1].id)


def build(session: Any, layer: str, contact_cache_slots: int | None = None) -> str:
    from . import skin_jobs

    doc = session.document
    if layer != ROOT and not current(doc, session.resources, parent(doc, layer).id):
        raise ValueError("Wait for the preceding guide layer to finish.")
    if contact_cache_slots is not None and layer != ROOT:
        raise ValueError("The contact cache applies to the skeletal guide.")
    return skin_jobs.build(session, doc.guiding_surface.layer(layer).output, contact_cache_slots)


def describe(session: Any, doc: Any, row: Any, number: int) -> dict[str, Any]:
    ready = current(doc, session.resources, row.id)
    state = guiding_surface.stage_state(session, row.output, ready)
    data = session.resources.skin.get(row.stage.data)
    shared = number > 0 and doc.guiding_surface.layers[number - 1].stage.data == row.stage.data
    warnings = layer_warnings(data.metadata) if data and not shared else ()
    ready = ready and state["state"] == "current"
    removal = removal_info(doc, row, number, ready)
    return dict(id=row.id, number=number, current=ready, warnings=warnings, asset=row.stage.asset, revision=row.stage.revision) | state | removal


def removal_info(doc: Any, row: Any, number: int, ready: bool) -> Any:
    if not number or not ready:
        return dict(removable=False)
    previous = doc.guiding_surface.layers[number - 1]
    if previous.stage.data != row.stage.data or tissues(doc, previous.id):
        return dict(removable=False)
    bound = [dict(id=o.id, name=o.name) for o in doc.objects if guide_support.on_layer(o, row.id)]
    return dict(removable=True, predecessor=previous.id, bindings=bound)


@lru_cache(maxsize=16)
def layer_warnings(metadata: bytes) -> Any:
    import json

    return json.loads(metadata).get("audit", {}).get("peer_overlaps", ())
