"""Owned, revision-checked assessment of imported SCP source replacement."""

from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import Any
from uuid import uuid4

from anthroforge.core.results import Port
from anthroforge.native import topology

from . import (
    construction_tasks,
    dependencies,
    entity_revisions,
    graph_assets,
    graph_hook_lifecycle,
    joint_operations,
    previews,
    reconciliation,
    replacement_assessments,
    replacement_status,
)
from . import graph_proposals as proposals
from . import mesh_replacement_policy as policy
from .assets import Asset
from .construction_evaluator import Evaluation
from .evaluation_results import accepted_result
from .geometry_outputs import anatomical_result
from .importing import with_construction
from .replacement_reviews import (
    Candidate,
    bundle,
    install_records,
)
from .resources import Resources
from .task_workloads import source_file


def selected(session: Any, target: str) -> Any:
    item = session.editable(target)
    if item.primitive is None:
        raise ValueError("Replace source requires a graph SCP.")
    return item


def assess(session: Any, target: str, path: str) -> Any:
    """A new graph SCP file for the target's source; a graph file records its units."""
    replacement_status.assess(session, "mesh_replacement", target).require()
    selected(session, target)
    source = Path(path).resolve(strict=True)
    graph_assets.require_graph(source)
    return start(session, target, source)


def compute(session: Any, target: str, source: Path, payload: Any, cancel: Any) -> Candidate:
    document, resources = payload
    source_asset = graph_assets.source_asset(session.engine, source, cancel)
    return replacement(session.engine, target, document, resources, source_asset, cancel)


def replacement(
    engine: Any, target: str, document: Any, resources: Resources, source_asset: Asset, cancel: Any
) -> Candidate:
    before = resources.snapshot()
    original = document.entity(target)
    item, candidate = candidate_geometry(
        engine, document, resources, original, source_asset, cancel
    )
    matching = same_surface(original, item, resources, cancel)
    changes = reviewed_changes(document, original, item, matching)
    context = reconciliation.Recapture(engine, document, candidate, resources, cancel.handle)
    entities, objects = reconciliation.recapture(context, target, changes)
    entities = {item.id: item, **entities}
    return bundle(document, target, entities, objects, before, resources, changes, matching)


def reviewed_changes(document: Any, original: Any, item: Any, matching: bool) -> Any:
    """The rebinds a new topology needs, and for a new graph file the cleared joint picks."""
    picks = proposals.joint_picks(document, original, item.construction is not None)
    return (*policy.assess(document, original, matching), *picks)


def candidate_geometry(
    engine: Any, document: Any, resources: Any, original: Any, source: Asset, cancel: Any
) -> tuple[Any, Any]:
    """The bone on its new source, evaluated with its hooks moved to the new graph."""
    source_key, result_key = str(uuid4()), str(uuid4())
    resources.meshes[source_key] = source
    item = replace(original, primitive=replace(original.primitive, source=source_key))
    item = with_construction(item, source)  # A new graph file brings its own construction.
    item = entity_revisions.authored(original, item)
    document = rebound_document(engine, document, resources, item, original)
    return evaluate_candidate(engine, document, resources, item, result_key, cancel)


def rebound_document(engine: Any, document: Any, resources: Any, item: Any, original: Any) -> Any:
    """A new graph file's identities mean other controls: hooks move to the nearest ones."""
    if item.construction is None:
        return document
    meshes = resources.meshes
    hooks, _ = graph_hook_lifecycle.hooks_after(engine, document, meshes, item, original)
    return graph_hook_lifecycle.with_hooks(document, item, hooks)


def evaluate_candidate(
    engine: Any, document: Any, resources: Any, item: Any, result_key: str, cancel: Any
) -> tuple[Any, Any]:
    meshes = {k: a.mesh for k, a in resources.meshes.items()}
    graphs = {k: a for k, a in resources.meshes.items() if a.graph}
    mesh = Evaluation(engine, document, meshes, cancel, graphs).geometry(item)
    resources.meshes[result_key] = Asset(mesh, "generated", "", 1.0, False)
    inputs = dependencies.ports(document, Port(item.id, "geometry"))
    result = accepted_result(document, item, inputs, result_key)
    item = anatomical_result(item, result)
    return item, replace(
        document, entities=tuple(item if e.id == item.id else e for e in document.entities)
    )


def apply(session: Any, token: str, approved: list[str] | None = None) -> str:
    value, candidate = require_candidate(session, token, approved or [])
    selected(session, value.target)
    for name in Resources.__dataclass_fields__:
        getattr(session.resources, name).update(getattr(candidate.resources, name))
    install_records(session, candidate, **rebound_hooks(session, candidate, value.target))
    joint_operations.reprojected(session, value.target, True)  # A new graph rejoins its joints.
    construction_tasks.propagate_result(session, value.target)
    target = value.target
    previews.cancel(session, "mesh_replacement")
    return str(target)


def cancel(session: Any) -> None:
    previews.cancel(session, "mesh_replacement")


def rebound_hooks(session: Any, candidate: Candidate, target: str) -> dict[str, Any]:
    """The hook fields that follow a graph SCP onto its new graph, installed with the bone."""
    item = candidate.entities[target]
    if item.construction is None:
        return {}
    previous = session.document.entity(target)
    return graph_hook_lifecycle.rebound(session, item, previous)[0]


def same_surface(original: Any, item: Any, resources: Any, cancel: Any) -> bool:
    """Whether the candidate's evaluated surface keeps the topology of the accepted one, which
    is what dependents are bound to (a graph SCP's surface is not its source mesh)."""
    accepted = resources.meshes.get(original.result.asset)
    accepted = accepted or resources.meshes[original.primitive.source]
    return topology.same_topology(
        accepted.mesh, resources.meshes[item.result.asset].mesh, cancel.handle
    )


def start(session: Any, target: str, source: Path) -> Any:
    worker = partial(compute, session, target, source)
    replacement_assessments.start(
        session, "mesh_replacement", target, worker, "mesh_import", partial(source_file, source)
    )
    return status(session)


def status(session: Any) -> dict[str, Any]:
    result = replacement_assessments.status(session, "mesh_replacement")
    result["matching_topology"] = result.pop("matching_correspondence")
    return result


def require_candidate(session: Any, token: str, approved: list[str]) -> Any:
    return replacement_assessments.require(session, "mesh_replacement", token, approved)
