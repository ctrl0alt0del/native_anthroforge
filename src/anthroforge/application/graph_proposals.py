"""Proposed construction edits of a graph SCP and what they do to its surface (specification_052
Q15, plan C8).

A proposal is a bone's new construction, plus the editor document when the edit is a
Prepare-stage change that gives the bone a new asset. An edit reshapes the bone when it changes
the asset, the face target or the smoothing: the rest surface, which surface dependents bind to,
is keyed by exactly those. A reshaping edit that would break dependents goes through the
assessed review (`graph_replacement`); every other edit applies directly. There is no lock.
"""

from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from anthroforge.core.bone_resolution import face_target
from anthroforge.core.construction import Primitive
from anthroforge.core.entities import SCP
from anthroforge.core.graph_construction import GraphConstruction
from anthroforge.core.replacement_reviews import Change

from . import graph_constructions, graph_skin_cache
from . import graph_scp as scp
from . import graph_scp_file as codec
from . import mesh_replacement_policy as policy


@dataclass(frozen=True)
class Proposal:
    entity: str
    value: GraphConstruction
    data: bytes | None = None  # The editor document of a Prepare-stage change.
    regions: tuple[Any, ...] = ()  # The project's catalogue regions when it was proposed.

    @property
    def rebuilt(self) -> bool:
        return self.data is not None


def edited(session: Any, item: SCP, fields: dict[str, Any]) -> Proposal:
    """A construction edit (`graph.update` fields) of the bone."""
    if "keep_percent" in fields:
        if "faces" in fields:
            raise ValueError("Specify a face target or a retention percentage.")
        doc = graph_skin_cache.source(session.assets[source_key(item)])
        working = doc.preparation.working
        if working is None:
            raise ValueError("The surface needs a prepared working mesh.")
        faces = face_target(len(working.vertices), len(working.triangles), fields["keep_percent"])
        fields = dict(fields, faces=faces)
    elif "faces" in fields:
        fields = dict(fields, keep_percent=None)
    return Proposal(item.id, replace(construction(item), **fields))


def applied(session: Any, item: SCP, data: bytes) -> Proposal:
    """The graph editor's document for the bone; a new asset only for a Prepare-stage change."""
    document = codec.decode(data)
    asset = session.assets[source_key(item)]
    rebuilt = not same_preparation(graph_skin_cache.source(asset), document)
    value = graph_constructions.construction(document)
    return Proposal(item.id, value, data if rebuilt else None)


def with_regions(session: Any, proposal: Proposal) -> Proposal:
    from .reconstruction_state import state

    return replace(proposal, regions=tuple(state(session).regions))


def reshapes(item: SCP, proposal: Proposal) -> bool:
    surface = graph_constructions.surface_settings
    return proposal.rebuilt or surface(construction(item)) != surface(proposal.value)


def breaking(document: Any, item: SCP, proposal: Proposal) -> tuple[Change, ...]:
    """The changes a new topology, or a rebuild's cleared joint picks, would need approved;
    none when the surface stays."""
    rows = unfollowed(document, item, proposal, False) if reshapes(item, proposal) else ()
    return (*rows, *joint_picks(document, item, proposal.rebuilt))


def unfollowed(document: Any, item: SCP, proposal: Proposal, matching: bool) -> tuple[Change, ...]:
    """The dependents and catalogue regions a new topology leaves behind."""
    if matching:
        return ()
    return (*changes(document, item, False), *policy.regions(proposal.regions, item.id))


def joint_picks(document: Any, item: SCP, rebuilt: bool) -> list[Change]:
    """A rebuilt bone's new graph means other controls, so every manually picked joint touching
    it is cleared and rejoins at the closest nodes (plan C7): one row each, for approval."""
    if not rebuilt:
        return []
    own = [item] if item.parent else []
    children = [e for e in document.entities if e.parent == item.id]
    picked = [e for e in own + children if e.joint is not None and e.joint.manual]
    text = "Clear the picked joint nodes of {}; it rejoins at the closest nodes."
    return [Change("joint_pick:" + e.id, e.id, "JOINT_PICK", text.format(e.name)) for e in picked]


def changes(document: Any, item: SCP, matching: bool) -> tuple[Change, ...]:
    """What a new surface topology needs approved: the surface dependents that cannot follow."""
    return policy.assess(document, item, matching)


def require_reviewed(session: Any, item: SCP, proposal: Proposal) -> None:
    rows = breaking(session.document, item, with_regions(session, proposal))
    if rows:
        raise ValueError(
            f"This change gives {item.name} a new surface that {len(rows)} dependent binding(s) "
            "cannot follow; assess it for approval first."
        )


def primitive(item: SCP) -> Primitive:
    """The graph SCP's primitive, which names its source asset."""
    if item.primitive is None:
        raise ValueError(f"{item.name} is not a graph SCP.")
    return item.primitive


def source_key(item: SCP) -> str:
    return primitive(item).source


def construction(item: SCP) -> GraphConstruction:
    if item.construction is None:
        raise ValueError(f"{item.name} is not a graph SCP.")
    return item.construction


def same_preparation(asset: scp.GraphScp, document: scp.GraphScp) -> bool:
    """Whether the document keeps the asset's prepared mesh and raw graph (no Prepare edit)."""
    before, after = asset.preparation, document.preparation
    if asset.inputs != document.inputs or _settings(before) != _settings(after):
        return False
    if not _arrays_equal(before.working, after.working, ("vertices", "triangles")):
        return False
    first, second = (None if d.graph is None else d.graph.raw for d in (asset, document))
    return _arrays_equal(first, second, ("nodes", "edges", "offsets", "correspondence"))


def _settings(state: scp.PreparationState) -> scp.PreparationState:
    return replace(state, working=None)


def _arrays_equal(first: Any, second: Any, names: tuple[str, ...]) -> bool:
    if first is None or second is None:
        return first is second
    return all(np.array_equal(getattr(first, n), getattr(second, n)) for n in names)
