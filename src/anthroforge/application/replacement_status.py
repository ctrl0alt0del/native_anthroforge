"""Replacement action providers reuse the exact guards used to assess and commit."""

from dataclasses import asdict
from functools import partial
from typing import Any

from . import operation_status

ACTIONS = {
    "mesh_replacement": ("replacing a source mesh", "Select an imported or graph SCP."),
    "tissue_retarget": ("changing a tissue source", "Select a Tissue."),
    "graph_replacement": ("applying graph changes", "Select a graph SCP."),
}


def validate_start(session: Any, slot: str, target: str) -> None:
    if session.history.before is not None or session.waiting_save:
        raise ValueError("Finish the current edit before " + ACTIONS[slot][0] + ".")
    validate_target(session, slot, target)


def validate_target(session: Any, slot: str, target: str) -> None:
    if not target:
        raise ValueError(ACTIONS[slot][1])
    selector(slot)(session, target)


def selector(slot: str) -> Any:
    from .graph_replacement import selected as graph
    from .mesh_replacement import selected as mesh
    from .tissue_operations import tissue

    return {"mesh_replacement": mesh, "tissue_retarget": tissue, "graph_replacement": graph}[slot]


def assess(session: Any, slot: str, target: str) -> operation_status.Eligibility:
    return operation_status.assess(partial(validate_start, session, slot, target))


def application(session: Any, slot: str) -> operation_status.Eligibility:
    from .replacement_assessments import ready

    value = getattr(session, slot)
    return operation_status.assess(partial(ready, session, slot, value.token))


def describe(session: Any, slot: str, target: str) -> dict[str, Any]:
    return dict(
        start=asdict(assess(session, slot, target)), apply=asdict(application(session, slot))
    )
