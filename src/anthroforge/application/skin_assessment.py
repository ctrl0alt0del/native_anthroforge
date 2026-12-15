"""Read-only metadata assessments; geometry compatibility stays on coordinator workers."""

import json
from typing import Any

from anthroforge.core import skin_sources
from anthroforge.core.entities import SCP
from anthroforge.core.results import Port, geometry_asset
from anthroforge.core.skin_pipeline import Assessment, Condition, Inputs
from anthroforge.core.tissues import TissueVCP

from . import skin_stages, skin_status, skin_update_tasks
from .construction_policy import revisions


def assess(document: Any, resources: Any) -> Inputs:
    return Inputs(
        sources(document, resources),
        draft(document, resources),
        topology(document, resources),
        reference(document, resources),
        final_current(document, resources),
    )


def final_current(document: Any, resources: Any) -> bool:
    from .guide_retirement import incomplete_final

    if incomplete_final(document):
        return False
    skin = document.skin
    data = resources.skin.get(skin.final.data)
    if data is None or json.loads(data.metadata).get("reference") != skin.reference:
        return False
    ports = skin_update_tasks.inputs(resources, document) - {
        Port(str(document.id), "skin_reference")
    }
    return current(document, skin.final, ports)


def current(document: Any, stage: Any, ports: set[Port]) -> bool:
    if not stage.asset or stage.pending or stage.status != "ready":
        return False
    reads = {Port(r.owner, r.output): r for r in stage.inputs}
    try:
        return all(reads.get(Port(r.owner, r.output)) == r for r in revisions(document, ports))
    except (KeyError, ValueError):
        return False


def draft(document: Any, resources: Any) -> Assessment:
    if reason := skin_status.draft_reason(document):
        return Assessment(Condition.UNAVAILABLE, reason)
    stage = document.guiding_surface.layers[-1].stage
    if stage.asset not in resources.meshes or stage.data not in resources.skin:
        return Assessment(Condition.MISSING, "Draft skin is required.")
    from . import guide_layers
    if not guide_layers.current(document, resources, document.guiding_surface.layers[-1].id):
        return Assessment(Condition.STALE, "Draft skin needs the committed anatomy.")
    return Assessment()


def membership(document: Any, data: Any) -> bool:
    info = json.loads(data.metadata)
    if "sources" not in info:
        return False
    return compatible_sources(document, info)


def compatible_sources(document: Any, info: Any) -> bool:
    guided = "skeletal_guide" in info or info.get("guide_topology", False)
    old = tuple((r["owner"], r["kind"], r["instance"]) for r in info["sources"] if not guided or r["kind"] == "SCP")
    current = tuple((r.owner, r.kind, r.instance) for r in skin_sources.contributors(document) if not guided or r.kind == "SCP")
    return old == current


def topology(document: Any, resources: Any) -> Assessment:
    skin = document.skin
    stage = skin.pending_topology if skin.pending_topology.asset else skin.topology
    data = resources.skin.get(stage.data)
    if stage.asset not in resources.meshes or data is None:
        return Assessment(Condition.MISSING, "Skin topology is required.")
    if not membership(document, data):
        return Assessment(Condition.INCOMPATIBLE, "Topology contributor identities changed.")
    if skin.pending_topology.asset and skin_status.pending_reason(document):
        return Assessment(Condition.STALE, "Retained topology needs current anatomy.")
    return Assessment()


def reference(document: Any, resources: Any) -> Assessment:
    skin = document.skin
    data = resources.skin.get(skin.reference)
    if data is None or skin.final.asset not in resources.meshes:
        return Assessment(Condition.MISSING, "A deformation reference is required.")
    if not membership(document, data):
        return Assessment(Condition.INCOMPATIBLE, "Reference contributor identities changed.")
    if set(skin.reference_sources) - resources.meshes.keys():
        return Assessment(Condition.INCOMPATIBLE, "Retained anatomical material is unavailable.")
    if resources.meshes[skin.final.asset].mesh.counts[0] != len(data.arrays["vertex_ids"]):
        return Assessment(Condition.MISSING, "Skin vertex identities need a new reference.")
    return Assessment()


def sources(document: Any, resources: Any) -> Assessment:
    from .guide_retirement import incomplete_final

    if incomplete_final(document):
        return Assessment(Condition.UNAVAILABLE, "Resolve missing checkpoints and detached Final inputs.")
    rows = skin_sources.contributors(document)
    if not rows:
        return Assessment(Condition.EMPTY, "No contributing anatomy.")
    policy = tissue_policy(document, resources)
    for row in rows:
        state = source(document.object(row.owner), resources, policy)
        if state.condition != Condition.READY:
            return state
    return Assessment()


def source(item: Any, resources: Any, policy: str = "FINISHED") -> Assessment:
    result = skin_status.source_result(item, "SCP" if isinstance(item, SCP) else "TISSUE", policy)
    error = (result.error or item.error) if isinstance(item, SCP) else tissue_failure(item, policy)
    if error or result.status in ("failed", "invalid", "cancelled"):
        return Assessment(Condition.FAILED, f"{item.name}: {error or result.status}")
    pending_pose = isinstance(item, SCP) and bool(item.parent) and item.status != "ready"
    asset = geometry_asset(item) if isinstance(item, SCP) else result.asset
    if result.status == "pending" or pending_pose or asset not in resources.meshes:
        return Assessment(Condition.WAITING, f"Waiting for {item.name}.")
    return Assessment()


def tissue_failure(item: TissueVCP, policy: str) -> str:
    stages = ("base", "rest") if policy == "INFLATED_REST" else ("base", "rest", "intrinsic", "final")
    for name in stages:
        result = getattr(item, name + "_result")
        if result.error:
            return f"{name}: {result.error}"
    return ""


def tissue_policy(document: Any, resources: Any) -> str:
    data = resources.skin.get(document.skin.reference)
    if document.skin.update_mode == "FINAL" and data:
        return str(json.loads(data.metadata).get("tissue_surface", "FINISHED"))
    return "FINISHED"


def required(document: Any, resources: Any, stage: str) -> Assessment:
    inputs = (
        skin_update_tasks.inputs(resources, document)
        if stage == "deformation"
        else skin_stages.policy(stage).inputs(document)
    )
    for port in inputs:
        state = required_port(document, resources, port)
        if state.condition != Condition.READY:
            return state
    return Assessment()


def required_port(document: Any, resources: Any, port: Port) -> Assessment:
    item = document.registry.records.get(port.owner) or document.index.entities.get(port.owner)
    if port.output in ("pose", "local_pose") and item is not None:
        return pose_status(item)
    result = getattr(item, port.output + "_result", None)
    if result is not None and port.output in ("base", "rest", "intrinsic", "final"):
        if port.output == "base" and item.base_state.kind == "POINT" and result.revision:
            return result_status(item.name, port.output, result)
        catalog = resources.paths if port.output == "base" and item.base_state.kind == "CURVE" else resources.meshes
        return required_result(item.name, port.output, result, catalog)
    if result is None and isinstance(item, TissueVCP):
        return Assessment()
    result = result or getattr(item, "result", None)
    return result_status(item.name, port.output, result) if result is not None else Assessment()


def pose_status(item: Any) -> Assessment:
    if isinstance(item, SCP) and not item.parent:
        return Assessment()
    status = getattr(item, "status", "ready")
    if status == "failed":
        return Assessment(Condition.FAILED, f"{item.name} pose: {item.error}")
    if status != "ready":
        return Assessment(Condition.WAITING, f"Waiting for {item.name} pose.")
    return Assessment()


def result_status(name: str, role: str, result: Any) -> Assessment:
    if result.error or result.status in ("failed", "invalid", "cancelled"):
        return Assessment(Condition.FAILED, f"{name} {role}: {result.error or result.status}")
    if result.status == "pending" or getattr(result, "pending", ()):
        return Assessment(Condition.WAITING, f"Waiting for {name} {role}.")
    return Assessment()


def required_result(name: str, role: str, result: Any, catalog: Any) -> Assessment:
    state = result_status(name, role, result)
    if state.condition != Condition.READY:
        return state
    if result.asset not in catalog:
        return Assessment(Condition.WAITING, f"Waiting for {name} {role}.")
    return Assessment()
