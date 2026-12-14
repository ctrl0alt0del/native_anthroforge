"""Graph SCP editor session (specification §3, §7): immutable editor states holding the document
and the native results derived from it, and the editor's own undo history.

Each user gesture is one operation from a state to a new state (graph_editor_preparation,
graph_editor_graph and graph_editor_shape). Operations take owned inputs, so a client can run a
slow one such as MCS on a worker and push its result. The history keeps whole states, so undo
restores cached results instead of recomputing them. Stage resets are ordinary steps.
"""

import tempfile
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.native import bone_graph
from anthroforge.native.bone_graph import BuiltGraph, PreparedGraph
from anthroforge.native.bone_mesh import DEFAULT_REPAIR, RepairSettings
from anthroforge.native.bone_skin import Binding
from anthroforge.native.mesh import GeometryEngine, Mesh
from anthroforge.native.skeleton import RawGraph

from . import graph_preparation as prep
from . import graph_scp as scp
from . import graph_scp_file as codec
from . import graph_shape

HISTORY_LIMIT = 200  # Undo steps kept.
DEFAULT_IMPORT = prep.ImportSettings()


@dataclass(frozen=True)
class Session:
    """What stays fixed for one editor history: the engine and the imported embedded source."""

    engine: GeometryEngine
    source: prep.Source


@dataclass(frozen=True)
class EditorState:
    """One undo step: the document and what was derived from it (None until needed)."""

    document: scp.GraphScp
    preparation: prep.Preparation | None = None
    graph: PreparedGraph | None = None  # The raw graph prepared, and mirrored when it is.
    built: BuiltGraph | None = None
    binding: Binding | None = None
    shaped: NDArray[Any] | None = None  # The rest surface deformed by the control values.


class History:
    """Editor-local undo: a list of states and the current position."""

    def __init__(self, state: EditorState, limit: int = HISTORY_LIMIT) -> None:
        self._states, self._index, self.limit = [state], 0, limit

    @property
    def current(self) -> EditorState:
        return self._states[self._index]

    @property
    def can_undo(self) -> bool:
        return self._index > 0

    @property
    def can_redo(self) -> bool:
        return self._index < len(self._states) - 1

    def push(self, state: EditorState) -> None:
        """A gesture's result: drops the redo branch and the oldest step past the limit."""
        del self._states[self._index + 1 :]
        self._states.append(state)
        del self._states[: max(0, len(self._states) - self.limit)]
        self._index = len(self._states) - 1

    def refine(self, state: EditorState) -> None:
        """Replace the current state with one holding the same document and more cached results."""
        if state.document is not self.current.document:
            raise ValueError("A refined state must keep the current document.")
        self._states[self._index] = state

    def undo(self) -> EditorState:
        self._index -= int(self.can_undo)
        return self.current

    def redo(self) -> EditorState:
        self._index += int(self.can_redo)
        return self.current


def start(
    engine: GeometryEngine, path: Path, settings: prep.ImportSettings = DEFAULT_IMPORT
) -> tuple[Session, EditorState]:
    """New from mesh: import the file, identify the bone by default and prepare it."""
    data = path.read_bytes()
    source = prep.import_source(engine, path, settings)
    preparation = prep.prepare(source, prep.default_identity(source))
    inputs = scp.Inputs(path.name, data, scp.content_hash(data), preparation.identity, settings)
    identity = scp.new_identity(inputs, preparation.bone.array(0))
    state = preparation_state(preparation, DEFAULT_REPAIR, preparation.target)
    return Session(engine, source), EditorState(scp.GraphScp(identity, inputs, state), preparation)


def preparation_state(
    preparation: prep.Preparation,
    repair: RepairSettings,
    target: int,
    mirror: prep.Mirror | None = None,
) -> scp.PreparationState:
    mesh = preparation.working if preparation.ready else None
    working = None if mesh is None else scp.working(mesh.array(0), mesh.array(3))
    if preparation.keep_percent is not None:
        target = preparation.target
    report, reduction = preparation.report, preparation.reduction
    return scp.PreparationState(
        repair, report, target, reduction, working, mirror, keep_percent=preparation.keep_percent
    )


def open_file(engine: GeometryEngine, path: Path) -> tuple[Session, EditorState]:
    """Open a graph SCP file with the repaired source counts for the resolution controls."""
    document = codec.load(path)
    session = Session(engine, embedded_source(engine, document.inputs))
    return session, derive(session, document)


def save(state: EditorState, path: Path) -> None:
    codec.save(path, state.document)


def derive(session: Session, document: scp.GraphScp) -> EditorState:
    """The native results of a document, restoring its built graph instead of rebuilding it."""
    from .graph_editor_preparation import with_preparation

    state = with_preparation(session, EditorState(document))
    if document.graph is None or document.preparation.working is None:
        return state
    working, graph = document.preparation.working, document.graph
    mesh = (working.vertices, working.triangles)
    built = bone_graph.restore(session.engine, graph.built, mesh, graph.twins)
    state = replace(state, graph=prepared_graph(session.engine, document), built=built)
    return bound(state) if document.shape is not None else state


def prepared_graph(engine: GeometryEngine, document: scp.GraphScp) -> PreparedGraph:
    graph = document.graph
    if graph is None:
        raise ValueError("The graph needs a prepared working mesh.")
    return prepare_raw(engine, document.preparation, graph.raw, graph.mirrored)


def prepare_raw(
    engine: GeometryEngine, state: scp.PreparationState, raw: RawGraph, mirrored: bool
) -> PreparedGraph:
    working, mirror = state.working, state.mirror
    if working is None:
        raise ValueError("The graph needs a prepared working mesh.")
    prepared = PreparedGraph(engine, raw, working.vertices, working.triangles)
    if not mirrored:
        return prepared
    if mirror is None:
        raise ValueError("Graph mirroring needs a mirror plane.")
    return prepared.mirrored((*mirror.plane.point, *mirror.plane.normal), mirror.side)


def bound(state: EditorState) -> EditorState:
    """The rest surface bound to the built graph and deformed by the control values."""
    shape = state.document.shape
    if shape is None or state.built is None:
        raise ValueError("Binding needs a built graph and a shape.")
    binding = graph_shape.bind(state.built, shape.rest)
    return replace(state, binding=binding, shaped=binding.deform(shape.controls))


def working_mesh(engine: GeometryEngine, working: scp.Working) -> Mesh:
    corners = working.triangles.reshape(-1)
    return engine.create_mesh(working.vertices, corners, np.arange(0, len(corners) + 1, 3))


def embedded_source(engine: GeometryEngine, inputs: scp.Inputs) -> prep.Source:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / inputs.file_name
        path.write_bytes(inputs.data)
        return prep.import_source(engine, path, inputs.settings)
