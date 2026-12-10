"""Graph-stage operations of the graph SCP editor (specification §5.2–5.3): detail level,
restore, delete and merge, slid handles and graph mirroring.

Every change rebuilds the graph in one step. Detail, remove, merge and slide edits keep each
surviving control's shape values and the FK root by persistent identity (architecture_052 A2);
turning graph mirroring on or off resets them (§3). The rest surface and its settings stay, since
they do not depend on the graph. On a mirrored graph every rule holds both twins and slides are
mirrored.
"""

from dataclasses import replace
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.native.bone_graph import BuiltGraph, PreparedGraph, Rules
from anthroforge.native.bone_skin import rest_controls
from anthroforge.native.mesh import GeometryEngine

from . import graph_control_keys as control_keys
from . import graph_mirroring as mirroring
from . import graph_scp as scp
from . import graph_shape
from .graph_editor import EditorState, Session, bound, prepared_graph, working_mesh

THRESHOLD = 3.0  # Default detail level (§5.2).
RULES = Rules()
LEAF, INTERNAL = 0, 1  # Branch kinds.


def edit_resets(state: EditorState) -> tuple[str, ...]:
    """What a detail, remove, merge or slide edit may discard: only the values of the controls
    it removes, which are known once it is built."""
    return ("edits of the controls it removes",) if "shape edits" in resets(state) else ()


def resets(state: EditorState) -> tuple[str, ...]:
    """What a new graph (a Prepare change, or graph mirroring) discards: shape edits and a
    chosen FK root."""
    shape, graph = state.document.shape, state.document.graph
    edited = shape is not None and not np.array_equal(
        shape.controls, rest_controls(len(shape.controls))
    )
    rooted = graph is not None and graph.fk_root is not None
    return tuple(name for name, lost in (("shape edits", edited), ("FK root", rooted)) if lost)


def mirroring_resets(state: EditorState) -> tuple[str, ...]:
    """What turning graph mirroring on or off would discard: also the slid handles."""
    slid = bool(_graph(state).rules.slides)
    return (*(("slid handles",) if slid else ()), *resets(state))


def rebuilt(session: Session, state: EditorState, prepared: PreparedGraph) -> EditorState:
    """Build the document's graph state on prepared, with the shape at its defaults."""
    graph = _graph(state)
    built = prepared.build(graph.threshold, graph.rules)
    twins = built.control_twins() if graph.mirrored else None
    graph = replace(graph, built=built.arrays, twins=twins, fk_root=None)
    shape = default_shape(session.engine, state.document, len(built.arrays["control_kind"]))
    document = replace(state.document, graph=graph, shape=shape)
    return bound(EditorState(document, state.preparation, prepared, built))


def set_threshold(session: Session, state: EditorState, threshold: float) -> EditorState:
    return _ruled(session, state, threshold=float(threshold))


def delete_branch(session: Session, state: EditorState, branch: int) -> EditorState:
    """Remove an end branch of the built graph."""
    ends, rules = _pair(state, _leaf_end(state, branch)), _graph(state).rules
    suppress, protect = (*rules.suppress, *ends), tuple(n for n in rules.protect if n not in ends)
    changed = replace(rules, suppress=suppress, protect=protect)
    return _ruled(session, state, rules=_closed(state, changed))


def restore_branch(session: Session, state: EditorState, node: int) -> EditorState:
    """Bring back a pruned or deleted end branch, given its end node from pruned_branches."""
    ends, rules = _pair(state, int(node)), _graph(state).rules
    protect, suppress = (*rules.protect, *ends), tuple(n for n in rules.suppress if n not in ends)
    changed = replace(rules, protect=protect, suppress=suppress)
    return _ruled(session, state, rules=_closed(state, changed))


def merge_branch(session: Session, state: EditorState, branch: int) -> EditorState:
    """Merge the two junctions an internal branch joins."""
    arrays = _built(state).arrays
    if int(arrays["branch_kind"][branch]) != INTERNAL:
        raise ValueError("Only a branch between two junctions merges them.")
    path = arrays["paths"][arrays["path_offsets"][branch] : arrays["path_offsets"][branch + 1]]
    rules = _graph(state).rules
    collapse = (*rules.collapse, *(int(node) for node in path))
    return _ruled(session, state, rules=_closed(state, replace(rules, collapse=collapse)))


def slide_handle(session: Session, state: EditorState, control: int, target: Any) -> EditorState:
    """Slide a mid-branch handle along its branch to the point nearest target, between its
    neighbours; on a mirrored graph its twin too. Junctions and ends do not slide."""
    graph, prepared = _graph(state), _prepared(state)
    if graph.mirrored:
        plane = _plane(state)
        arguments = (prepared, graph.threshold, graph.rules, plane, graph.twins, control, target)
        rules = mirroring.mirrored_slide(*arguments)
    else:
        rules = prepared.slide(graph.threshold, graph.rules, control, target)
    return _ruled(session, state, rules=rules)


def set_graph_mirroring(session: Session, state: EditorState, on: bool) -> EditorState:
    """Make the graph mirror-symmetric (§5.3) or plain again. Restore, delete and merge rules on
    remaining nodes stay, closed under twins; slid handles are dropped."""
    graph = replace(_graph(state), mirrored=on)
    document = replace(state.document, graph=graph)
    prepared = prepared_graph(session.engine, document)
    kept = _existing(graph.rules, prepared.node_count)
    rules = mirroring.mirrored_rules(kept, prepared.twins()) if on else kept
    document = replace(document, graph=replace(graph, rules=rules))
    return rebuilt(session, replace(state, document=document), prepared)


def pruned_branches(state: EditorState) -> list[tuple[int, NDArray[Any]]]:
    """End branches pruned or deleted at this detail level: their end node, for restore_branch,
    and their samples, for display."""
    graph, shown = _graph(state), set(_built(state).arrays["key_nodes"].tolist())
    full = _prepared(state).build(0.0, replace(graph.rules, suppress=())).arrays
    result = []
    for branch in np.flatnonzero(full["branch_kind"] == LEAF):
        node = _end_node(full, int(branch))
        if node not in shown:
            samples = full["samples"][
                full["sample_offsets"][branch] : full["sample_offsets"][branch + 1]
            ]
            result.append((node, samples.copy()))
    return result


def _ruled(session: Session, state: EditorState, **changes: Any) -> EditorState:
    document = replace(state.document, graph=replace(_graph(state), **changes))
    return kept(state, rebuilt(session, replace(state, document=document), _prepared(state)))


def kept(before: EditorState, after: EditorState) -> EditorState:
    """A detail, remove, merge or slide edit keeps each surviving control's values and the FK
    root by persistent identity (architecture_052 A2); only new controls start at rest."""
    old, new = before.document.shape, after.document.shape
    if old is None or new is None or before.built is None or after.built is None:
        return after
    old_keys = control_keys.keys(before.built.arrays)
    new_keys = control_keys.keys(after.built.arrays)
    rows = dict(zip(old_keys, old.controls, strict=True))
    pairs = zip(new_keys, new.controls, strict=True)
    values = np.array([rows.get(key, rest) for key, rest in pairs], float)
    graph = replace(_graph(after), fk_root=kept_root(_graph(before).fk_root, old_keys, new_keys))
    document = replace(after.document, graph=graph, shape=replace(new, controls=values))
    return bound(replace(after, document=document))


def kept_root(root: int | None, old_keys: Any, new_keys: Any) -> int | None:
    """The FK root's index in the new graph, or the automatic root when it did not survive."""
    if root is None or old_keys[root] not in new_keys:
        return None
    return int(new_keys.index(old_keys[root]))


def default_shape(engine: GeometryEngine, document: scp.GraphScp, controls: int) -> scp.ShapeState:
    """Rest control values; the document's rest surface, else one built with default settings."""
    values = rest_controls(controls)
    if document.shape is not None:
        return replace(document.shape, controls=values)
    working = document.preparation.working
    if working is None:
        raise ValueError("The shape needs a prepared working mesh.")
    settings = graph_shape.SurfaceSettings().resolved(len(working.vertices), len(working.triangles))
    rest = graph_shape.rest_surface(working_mesh(engine, working), settings)
    return scp.ShapeState(values, scp.LOCAL, settings, rest)


def _leaf_end(state: EditorState, branch: int) -> int:
    arrays = _built(state).arrays
    if not 0 <= branch < len(arrays["branch_kind"]) or arrays["branch_kind"][branch] != LEAF:
        raise ValueError("Only an end branch can be deleted.")
    return _end_node(arrays, branch)


def _end_node(arrays: dict[str, NDArray[Any]], branch: int) -> int:
    """The raw node of an end branch's free end."""
    keys = arrays["branch_keys"][branch]
    end = keys[0] if arrays["key_degree"][keys[0]] == 1 else keys[1]
    return int(arrays["key_nodes"][end])


def _pair(state: EditorState, node: int) -> set[int]:
    """A raw node and, on a mirrored graph, its twin."""
    if not _graph(state).mirrored:
        return {node}
    twin = int(_prepared(state).twins()[node])
    return {node, twin} - {-1}


def _closed(state: EditorState, rules: Rules) -> Rules:
    unique = replace(rules, protect=_sorted(rules.protect), suppress=_sorted(rules.suppress))
    unique = replace(unique, collapse=_sorted(rules.collapse))
    return (
        mirroring.mirrored_rules(unique, _prepared(state).twins())
        if _graph(state).mirrored
        else unique
    )


def _existing(rules: Rules, count: int) -> Rules:
    def kept(nodes: tuple[int, ...]) -> tuple[int, ...]:
        return tuple(node for node in nodes if 0 <= node < count)

    protect, suppress, collapse = kept(rules.protect), kept(rules.suppress), kept(rules.collapse)
    return replace(rules, protect=protect, suppress=suppress, collapse=collapse, slides=())


def _sorted(nodes: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(sorted({int(node) for node in nodes}))


def _graph(state: EditorState) -> scp.GraphState:
    if state.document.graph is None:
        raise ValueError("The bone has no graph yet.")
    return state.document.graph


def _prepared(state: EditorState) -> PreparedGraph:
    if state.graph is None:
        raise ValueError("The graph is not prepared.")
    return state.graph


def _built(state: EditorState) -> BuiltGraph:
    if state.built is None:
        raise ValueError("The graph is not built.")
    return state.built


def _plane(state: EditorState) -> Any:
    mirror = state.document.preparation.mirror
    if mirror is None:
        raise ValueError("Graph mirroring needs a mirror plane.")
    return mirror.plane
