"""The assessed review of a graph edit that reshapes a bone (specification_052 Q15, plan C8).

It shares Replace source's lifecycle (`replacement_assessments`): the worker builds the bone
with its proposed construction (and new asset, for a Prepare-stage change) against an owned
snapshot, compares the new surface's topology with the accepted one, lists the surface
dependents that cannot follow it, and recaptures them. Approval installs the candidate as one
undoable change and rejoins the joints touching the bone. An edit that keeps the surface, or
breaks nothing, is reported "unchanged" and applies directly through `graph.apply` or
`graph.update`.
"""

from dataclasses import replace
from functools import partial
from typing import Any
from uuid import uuid4

from anthroforge.core.entities import SCP
from anthroforge.core.results import geometry_asset
from anthroforge.core.scheduling import Workload
from anthroforge.native import topology

from . import (
    construction_tasks,
    entity_revisions,
    graph_assets,
    graph_hook_lifecycle,
    graph_operations,
    graph_skin_cache,
    joint_operations,
    mesh_replacement,
    previews,
    reconciliation,
    replacement_assessments,
    replacement_status,
)
from . import graph_control_keys as control_keys
from . import graph_proposals as proposals
from .graph_proposals import Proposal
from .replacement_reviews import Candidate, bundle, install_records
from .resources import Resources

SLOT = "graph_replacement"


def selected(session: Any, entity: str) -> SCP:
    item = session.editable(entity)
    proposals.construction(item)
    return item  # type: ignore[no-any-return]


def assess(session: Any, entity: str, data: bytes | None = None, **fields: Any) -> Any:
    """Assess an Apply from the graph editor (`data`) or a construction edit (`fields`)."""
    replacement_status.assess(session, SLOT, entity).require()
    item = selected(session, entity)
    proposal = (
        proposals.applied(session, item, data) if data else proposals.edited(session, item, fields)
    )
    proposal = proposals.with_regions(session, proposal)
    if not proposals.breaking(session.document, item, proposal):
        return dict(state="unchanged", target=entity)
    worker = partial(compute, session.engine, proposal)
    workload = partial(edit_workload, len(data or b""))
    return replacement_assessments.start(session, SLOT, entity, worker, "mesh_import", workload)


def edit_workload(size: int, document: Any) -> Workload:
    return Workload(entities=len(document.entities), bytes=size)


def compute(engine: Any, proposal: Proposal, payload: Any, cancel: Any) -> Candidate:
    document, resources = payload
    before, original = resources.snapshot(), document.entity(proposal.entity)
    item, dropped = proposed_item(engine, original, proposal, resources, cancel)
    hooked = rebound_document(engine, document, resources, item, original, proposal.rebuilt)
    item, candidate, matching = reviewed(engine, hooked, resources, original, item, cancel)
    changes = proposals.unfollowed(document, original, proposal, matching)
    changes = (*changes, *proposals.joint_picks(document, original, proposal.rebuilt))
    context = reconciliation.Recapture(engine, document, candidate, resources, cancel.handle)
    entities, objects = reconciliation.recapture(context, proposal.entity, changes)
    entities = {item.id: item, **entities}
    value = bundle(document, item.id, entities, objects, before, resources, changes, matching)
    return replace(value, report=dict(dropped=dropped, rebuilt=proposal.rebuilt))


def proposed_item(
    engine: Any, original: SCP, proposal: Proposal, resources: Resources, cancel: Any
) -> tuple[SCP, list[str]]:
    """The bone with the proposed construction, and the control values it drops."""
    item = with_asset(engine, original, proposal, resources, cancel)
    asset = resources.meshes[proposals.source_key(item)]
    built = graph_skin_cache.built(engine, asset, proposal.value)
    kept, dropped = graph_operations.surviving(control_keys.keys(built.arrays), proposal.value)
    item = entity_revisions.authored(original, replace(item, construction=kept))
    return item, [key.text() for key in dropped]


def rebound_document(
    engine: Any, document: Any, resources: Resources, item: SCP, original: SCP, rebuilt: bool
) -> Any:
    """The snapshot with the hooks bound as they will be on `item`, which the candidate is
    evaluated against; a rebuild moves them to the new graph's nearest controls."""
    previous = original if rebuilt else None
    hooks, _ = graph_hook_lifecycle.hooks_after(engine, document, resources.meshes, item, previous)
    return graph_hook_lifecycle.with_hooks(document, item, hooks)


def with_asset(
    engine: Any, item: SCP, proposal: Proposal, resources: Resources, cancel: Any
) -> SCP:
    """A Prepare-stage change bakes the editor document into a new asset of the bone."""
    if proposal.data is None:
        return item
    name = item.name + graph_assets.EXTENSION
    key, primitive = str(uuid4()), item.primitive
    if primitive is None:
        raise ValueError(f"{item.name} is not a graph SCP.")
    resources.meshes[key] = graph_assets.graph_asset(engine, proposal.data, name, cancel)
    return replace(item, primitive=replace(primitive, source=key))


def reviewed(
    engine: Any, document: Any, resources: Resources, original: SCP, item: SCP, cancel: Any
) -> tuple[SCP, Any, bool]:
    """The candidate evaluated, and whether it keeps the accepted surface's topology."""
    evaluated, candidate = evaluate(engine, document, resources, item, cancel)
    accepted, new = (resources.meshes[geometry_asset(e)].mesh for e in (original, evaluated))
    return evaluated, candidate, topology.same_topology(accepted, new, cancel.handle)


def evaluate(engine: Any, document: Any, resources: Resources, item: SCP, cancel: Any) -> Any:
    key = str(uuid4())
    return mesh_replacement.evaluate_candidate(engine, document, resources, item, key, cancel)


def apply(session: Any, token: str, approved: list[str] | None = None) -> dict[str, Any]:
    value, candidate = replacement_assessments.require(session, SLOT, token, approved or [])
    selected(session, value.target)
    for name in Resources.__dataclass_fields__:
        getattr(session.resources, name).update(getattr(candidate.resources, name))
    rebuilt = candidate.report["rebuilt"]
    previous = session.document.entity(value.target) if rebuilt else None
    item = candidate.entities[value.target]
    fields, hooks = graph_hook_lifecycle.rebound(session, item, previous)
    install_records(session, candidate, **fields)
    rejoined = joint_operations.reprojected(session, value.target, rebuilt)
    construction_tasks.propagate_result(session, value.target)
    previews.cancel(session, SLOT)
    report = dict(dropped=candidate.report["dropped"], rejoined=rejoined, hooks=hooks)
    return dict(target=value.target, **report)


def status(session: Any) -> dict[str, Any]:
    return replacement_assessments.status(session, SLOT)


def cancel(session: Any) -> None:
    previews.cancel(session, SLOT)
