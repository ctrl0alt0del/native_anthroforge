"""Preparation-stage operations of the graph SCP editor (specification §4): the bone, repair and
working resolution, the mirror plane and mirror half, then MCS into the Graph stage.

A change that invalidates the graph resets the Graph and Shape stages in the same step;
resets() names what such a change would discard, so a client can warn first (§3).
"""

from dataclasses import replace

from anthroforge.native import bone_mirror, skeleton
from anthroforge.native.bone_mesh import RepairSettings
from anthroforge.native.bone_mirror import Plane, Residual

from . import graph_editor_graph as graph_stage
from . import graph_preparation as prep
from . import graph_scp as scp
from .graph_editor import EditorState, Session, preparation_state, prepared_graph


def with_preparation(session: Session, state: EditorState) -> EditorState:
    """The same state with its native preparation results, recomputed from the document."""
    if state.preparation is not None:
        return state
    document = state.document
    p, identity = document.preparation, document.inputs.source
    target, percent = p.resolution
    prepared = prep.prepare(session.source, identity, p.repair, target, keep_percent=percent)
    return replace(state, preparation=prepared)


def resets(state: EditorState) -> tuple[str, ...]:
    """What a change that invalidates the graph would discard."""
    if state.document.graph is None:
        return ()
    return ("graph", *graph_stage.resets(state))


def reprepare(
    session: Session,
    state: EditorState,
    identity: prep.SourceIdentity | None = None,
    repair: RepairSettings | None = None,
    target: int | None = None,
    *,
    keep_percent: float | None = None,
) -> EditorState:
    """Rebuild the selected piece, carrying its resolution policy across bone switches."""
    current = state.document.preparation
    budget = (
        current.resolution if target is None and keep_percent is None else (target, keep_percent)
    )
    return _prepare_selection(session, state, identity, repair or current.repair, budget)


def _prepare_selection(
    session: Session,
    state: EditorState,
    identity: prep.SourceIdentity | None,
    repair: RepairSettings,
    budget: tuple[int | None, float | None],
) -> EditorState:
    chosen = identity or state.document.inputs.source
    prepared = prep.prepare(session.source, chosen, repair, budget[0], keep_percent=budget[1])
    return _reprepared(state, prepared, repair)


def _reprepared(
    state: EditorState, preparation: prep.Preparation, repair: RepairSettings
) -> EditorState:
    document = state.document
    chosen = preparation.identity
    kept = chosen == document.inputs.source and preparation.ready
    mirror = document.preparation.mirror if kept else None
    prepared = preparation_state(preparation, repair, preparation.target, mirror)
    inputs = replace(document.inputs, source=preparation.identity)
    changed = replace(document, inputs=inputs, preparation=prepared, graph=None, shape=None)
    return EditorState(changed, preparation)


def fit_mirror(session: Session, state: EditorState) -> tuple[prep.Mirror, Residual]:
    """The automatic plane and source side; set_mirror applies it."""
    return prep.fit_mirror(_ready(session, state)[1])


def mirror_residual(session: Session, state: EditorState, plane: Plane) -> Residual:
    return prep.mirror_residual(_ready(session, state)[1], plane)


def set_mirror(session: Session, state: EditorState, mirror: prep.Mirror | None) -> EditorState:
    """Set, move or clear the plane. The graph resets only when it depends on the plane: with
    mirror half on or a mirrored graph."""
    state, _ = _ready(session, state)
    current, graph = state.document.preparation, state.document.graph
    half = current.mirror_half and mirror is not None
    depends = current.mirror_half or (graph is not None and graph.mirrored)
    return _changed(state, replace(current, mirror=mirror, mirror_half=half), depends)


def set_mirror_half(session: Session, state: EditorState, on: bool) -> EditorState:
    """Build the working mesh from its source side (§4.3); refused when the result is not closed."""
    state, _ = _ready(session, state)
    current = state.document.preparation
    if on and current.mirror is None:
        raise ValueError("Mirror half needs a mirror plane.")
    return _changed(state, replace(current, mirror_half=on), True)


def extract(session: Session, state: EditorState) -> EditorState:
    """Run MCS on the working mesh and enter the Graph stage with default rules."""
    working = state.document.preparation.working
    if working is None:
        raise ValueError("MCS needs a bone that passed preparation.")
    raw = skeleton.extract(session.engine, working.vertices, working.triangles)
    graph = scp.GraphState(raw, graph_stage.THRESHOLD, graph_stage.RULES, False, None, {}, None)
    document = replace(state.document, graph=graph, shape=None)
    prepared = prepared_graph(session.engine, document)
    return graph_stage.rebuilt(session, replace(state, document=document), prepared)


def _ready(session: Session, state: EditorState) -> tuple[EditorState, prep.Preparation]:
    state = with_preparation(session, state)
    if state.preparation is None or not state.preparation.ready:
        raise ValueError("The mirror plane needs a bone that passed preparation.")
    return state, state.preparation


def _changed(state: EditorState, prepared: scp.PreparationState, reset: bool) -> EditorState:
    """The document with new preparation settings; a reset rebuilds the working mesh and drops
    the later stages, otherwise the working mesh is unchanged."""
    if not reset:
        kept = replace(prepared, working=state.document.preparation.working)
        return replace(state, document=replace(state.document, preparation=kept))
    working = replace(prepared, working=_working(state, prepared))
    document = replace(state.document, preparation=working, graph=None, shape=None)
    return EditorState(document, state.preparation)


def _working(state: EditorState, prepared: scp.PreparationState) -> scp.Working | None:
    mesh = state.preparation.working if state.preparation is not None else None
    if mesh is None or not prepared.mirror_half or prepared.mirror is None:
        return None if mesh is None else scp.working(mesh.array(0), mesh.array(3))
    half, report = bone_mirror.half(mesh, prepared.mirror.plane, prepared.mirror.side)
    if not report.closed_manifold:
        raise ValueError("Mirror half is not closed and manifold; the bone stays as it is.")
    return scp.working(half.array(0), half.array(3))
