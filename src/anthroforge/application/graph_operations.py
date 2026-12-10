"""Document edits of a graph SCP's construction (specification_052 §4.1): each is one undoable
change that rebuilds the SCP from its asset and the new fields.

Control values and hook bindings are keyed by persistent identity, so they survive an edit
that keeps their control; those of controls the new graph no longer has are dropped and
reported (`graph_hook_lifecycle` for the hooks).
"""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from anthroforge.core.entities import SCP
from anthroforge.core.graph_construction import GraphConstruction

from . import construction_tasks as tasks
from . import graph_control_keys as control_keys
from . import graph_hook_lifecycle, graph_skin_cache, joint_operations
from . import graph_proposals as proposals

if TYPE_CHECKING:
    from .session import Session

FIELDS = ("threshold", "faces", "smooth", "keep_percent")


def update(session: "Session", entity: str, **fields: Any) -> dict[str, Any]:
    """Change the detail level or the rest surface's face target and smoothing."""
    if not fields or set(fields) - set(FIELDS):
        raise ValueError(f"A graph SCP edit changes {', '.join(FIELDS)}.")
    item = session.editable(entity)
    proposal = proposals.edited(session, item, fields)
    proposals.require_reviewed(session, item, proposal)
    return install(session, entity, proposal.value)


def install(
    session: "Session", entity: str, value: GraphConstruction, previous: SCP | None = None
) -> dict[str, Any]:
    """The new construction, with the bone's joints and hook bindings following it; `previous` is
    the bone before a Prepare-stage change, which gave it a new asset."""
    item = session.editable(entity)
    asset = session.assets[proposals.source_key(item)]
    built = graph_skin_cache.built(session.engine, asset, value)
    kept, dropped = surviving(control_keys.keys(built.arrays), value)
    item = replace(item, construction=kept)
    fields, hooks = graph_hook_lifecycle.rebound(session, item, previous)
    session.replace_entities({entity: item}, **fields)
    rejoined = joint_operations.reprojected(session, entity, previous is not None)
    tasks.edited(session, {entity})
    return {"dropped": [key.text() for key in dropped], "rejoined": rejoined, "hooks": hooks}


def surviving(
    identities: tuple[Any, ...], value: GraphConstruction
) -> tuple[GraphConstruction, list[Any]]:
    present = set(identities)
    controls = tuple((key, row) for key, row in value.controls if key in present)
    dropped = [key for key, _ in value.controls if key not in present]
    root = value.fk_root if value.fk_root in present else None
    return replace(value, keys=identities, controls=controls, fk_root=root), dropped
