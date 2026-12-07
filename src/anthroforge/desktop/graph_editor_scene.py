"""What the graph SCP editor viewport shows for an editor state: native meshes for the bone, the
mirror plane and its reflection, and the graph as segments and control points.

The scene owns the native meshes it publishes and keeps the arrays that picking reads, so the
viewport and picking always agree. Previews (a dragged plane or control) replace the committed
values without touching the history.
"""

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.application import graph_editor_graph as graph_stage
from anthroforge.application import graph_editor_shape as shape_stage
from anthroforge.application import graph_scp as scp
from anthroforge.application.graph_editor import EditorState, working_mesh
from anthroforge.native.bone_mirror import Plane
from anthroforge.native.mesh import GeometryEngine, Mesh

PREPARATION, GRAPH, SHAPE = "Preparation", "Graph", "Shape"
END, JUNCTION, HANDLE = 0, 1, 2  # Control kinds.


@dataclass
class View:
    """The window's choices and previews; never part of the document."""

    stage: str = PREPARATION
    selection: tuple[str, int] | None = None  # ("control" | "branch" | "pruned", index)
    reflection: bool = True
    plane: Plane | None = None  # A plane being dragged.
    controls: NDArray[Any] | None = None  # Control values being dragged.
    shaped: NDArray[Any] | None = None  # The surface for those values.
    rest: tuple[int, NDArray[Any]] | None = None  # A control and its dragged rest point.


@dataclass
class Pickables:
    """The displayed graph, for picking."""

    controls: NDArray[Any] = field(default_factory=lambda: np.empty((0, 3)))
    kinds: NDArray[Any] = field(default_factory=lambda: np.empty(0, np.int64))
    segments: NDArray[Any] = field(default_factory=lambda: np.empty((0, 2, 3)))
    branches: NDArray[Any] = field(default_factory=lambda: np.empty(0, np.int64))
    pruned: NDArray[Any] = field(default_factory=lambda: np.empty((0, 2, 3)))
    pruned_index: NDArray[Any] = field(default_factory=lambda: np.empty(0, np.int64))


class EditorScene:
    def __init__(self, engine: GeometryEngine) -> None:
        self.engine = engine
        self.meshes: dict[str, tuple[tuple[Any, ...], Mesh]] = {}
        self.previous: list[Mesh] = []  # Released one publication later than replaced.
        self.picking = Pickables()
        self.pruned: tuple[Any, list[tuple[int, NDArray[Any]]]] = (None, [])

    def project(self, state: EditorState | None, view: View) -> dict[str, Any]:
        self.previous, self.picking = [], Pickables()
        if state is None:
            self.meshes = {}
            return dict(meshes=[], lines={}, points={}, size=1.0, center=[0.0, 0.0, 0.0])
        meshes = self._meshes(state, view)
        lines, points = self._graph(state, view)
        return dict(meshes=meshes, lines=lines, points=points, **_extent(state))

    def pruned_branches(self, state: EditorState) -> list[tuple[int, NDArray[Any]]]:
        """pruned_branches of the state, cached for its document."""
        if self.pruned[0] is not state.document:
            self.pruned = (state.document, graph_stage.pruned_branches(state))
        return self.pruned[1]

    def _meshes(self, state: EditorState, view: View) -> list[dict[str, Any]]:
        wanted = _wanted(state, view)
        rows = []
        for role, (key, build) in wanted.items():
            mesh = self._mesh(role, key, build)
            rows.extend(dict(role=role, handle=mesh.handle, chunk=i) for i in range(mesh.counts[4]))
        self.previous.extend(m for r, (_, m) in list(self.meshes.items()) if r not in wanted)
        self.meshes = {role: self.meshes[role] for role in wanted}
        return rows

    def _mesh(self, role: str, key: tuple[Any, ...], build: Any) -> Mesh:
        held = self.meshes.get(role)
        if (
            held is not None
            and len(held[0]) == len(key)
            and all(a is b for a, b in zip(held[0], key, strict=True))
        ):
            return held[1]
        if held is not None:
            self.previous.append(held[1])
        mesh = build(self.engine)
        self.meshes[role] = (key, mesh)
        return mesh

    def _graph(self, state: EditorState, view: View) -> tuple[dict[str, Any], dict[str, Any]]:
        if view.stage == PREPARATION or state.built is None:
            return {}, {}
        if view.stage == GRAPH:
            return self._rest_graph(state, view)
        return self._shaped_graph(state, view)

    def _rest_graph(self, state: EditorState, view: View) -> tuple[dict[str, Any], dict[str, Any]]:
        arrays = state.built.arrays if state.built is not None else {}
        segments, branches = _sample_segments(arrays)
        pruned = self.pruned_branches(state)
        pruned_segments, pruned_index = _pruned_segments(pruned)
        controls = np.array(arrays["control_points"], float)
        if view.rest is not None:
            controls[view.rest[0]] = view.rest[1]
        self.picking = Pickables(
            controls, arrays["control_kind"], segments, branches, pruned_segments, pruned_index
        )
        selected = _selected_segments(self.picking, view.selection)
        lines = dict(branches=_rows(segments), pruned=_rows(pruned_segments), selected=selected)
        return lines, _points(self.picking, view.selection, None)

    def _shaped_graph(
        self, state: EditorState, view: View
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        arrays = state.built.arrays if state.built is not None else {}
        values = view.controls if view.controls is not None else _controls(state)
        controls = np.asarray(arrays["control_points"], float) + values[:, 0:3]
        segments, branches = _control_segments(arrays, controls)
        self.picking = Pickables(controls, arrays["control_kind"], segments, branches)
        root = _fk_root(state)
        lines = dict(branches=_rows(segments), pruned=[], selected=[])
        return lines, _points(self.picking, view.selection, root)


def _wanted(state: EditorState, view: View) -> dict[str, tuple[tuple[Any, ...], Any]]:
    """The meshes to show by role, each with the arrays that identify it and its builder."""
    if view.stage == SHAPE and state.document.shape is not None and state.shaped is not None:
        return {"bone": _shaped_mesh(state, view)}
    working = state.document.preparation.working
    if working is None:
        bone = state.preparation.bone if state.preparation is not None else None
        return {} if bone is None else {"bone": ((bone,), lambda engine: bone)}
    wanted = {"bone": ((working,), lambda engine: working_mesh(engine, working))}
    plane = _plane(state, view)
    if view.stage == PREPARATION and plane is not None:
        wanted["plane"] = ((plane,), lambda engine: _plane_mesh(engine, plane, working.vertices))
        if view.reflection:
            wanted["reflection"] = ((working, plane), lambda e: _reflected(e, working, plane))
    return wanted


def _shaped_mesh(state: EditorState, view: View) -> tuple[tuple[Any, ...], Any]:
    shape = state.document.shape
    assert shape is not None
    vertices = view.shaped if view.shaped is not None else state.shaped
    triangles = shape.rest.triangles
    return (vertices, triangles), lambda engine: _mesh(engine, vertices, triangles)


def _plane(state: EditorState, view: View) -> Plane | None:
    if view.plane is not None:
        return view.plane
    mirror = state.document.preparation.mirror
    return None if mirror is None else mirror.plane


def _mesh(engine: GeometryEngine, vertices: Any, triangles: Any) -> Mesh:
    corners = np.asarray(triangles, np.int64).reshape(-1)
    return engine.create_mesh(vertices, corners, np.arange(0, len(corners) + 1, 3))


def _reflected(engine: GeometryEngine, working: Any, plane: Plane) -> Mesh:
    point, normal = np.asarray(plane.point), np.asarray(plane.normal)
    v = np.asarray(working.vertices, float)
    reflected = v - 2.0 * ((v - point) @ normal)[:, None] * normal
    return _mesh(engine, reflected, np.asarray(working.triangles)[:, ::-1])


def _plane_mesh(engine: GeometryEngine, plane: Plane, vertices: Any) -> Mesh:
    """A square on the plane, a little larger than the bone."""
    point, normal = np.asarray(plane.point), np.asarray(plane.normal)
    v = np.asarray(vertices, float)
    half = 0.6 * float(np.linalg.norm(v.max(axis=0) - v.min(axis=0)))
    helper = np.array([0.0, 0.0, 1.0]) if abs(normal[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(normal, helper)
    u /= np.linalg.norm(u)
    w = np.cross(normal, u)
    corners = [point + half * (a * u + b * w) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return _mesh(engine, np.array(corners), np.array([[0, 1, 2], [0, 2, 3]]))


def _extent(state: EditorState) -> dict[str, Any]:
    working = state.document.preparation.working
    if working is not None:
        v = np.asarray(working.vertices)
    elif state.preparation is not None:
        v = np.asarray(state.preparation.bone.array(0))
    else:
        return dict(size=1.0, center=[0.0, 0.0, 0.0])
    low, high = v.min(axis=0), v.max(axis=0)
    return dict(size=float(np.linalg.norm(high - low)), center=((low + high) / 2).tolist())


def _sample_segments(arrays: dict[str, NDArray[Any]]) -> tuple[NDArray[Any], NDArray[Any]]:
    offsets, samples = arrays["sample_offsets"], np.asarray(arrays["samples"], float)
    pairs, owners = [], []
    for branch in range(len(offsets) - 1):
        run = samples[offsets[branch] : offsets[branch + 1]]
        pairs.extend(np.stack([run[:-1], run[1:]], axis=1))
        owners.extend([branch] * max(0, len(run) - 1))
    return _segments(pairs), np.asarray(owners, np.int64)


def _control_segments(
    arrays: dict[str, NDArray[Any]], controls: NDArray[Any]
) -> tuple[NDArray[Any], NDArray[Any]]:
    offsets, ids = arrays["control_offsets"], arrays["control_ids"]
    pairs, owners = [], []
    for branch in range(len(offsets) - 1):
        run = controls[ids[offsets[branch] : offsets[branch + 1]]]
        pairs.extend(np.stack([run[:-1], run[1:]], axis=1))
        owners.extend([branch] * max(0, len(run) - 1))
    return _segments(pairs), np.asarray(owners, np.int64)


def _pruned_segments(pruned: list[tuple[int, NDArray[Any]]]) -> tuple[NDArray[Any], NDArray[Any]]:
    pairs, owners = [], []
    for index, (_, run) in enumerate(pruned):
        pairs.extend(np.stack([run[:-1], run[1:]], axis=1))
        owners.extend([index] * max(0, len(run) - 1))
    return _segments(pairs), np.asarray(owners, np.int64)


def _segments(pairs: list[Any]) -> NDArray[Any]:
    return np.asarray(pairs, float).reshape(-1, 2, 3)


def _rows(segments: NDArray[Any]) -> list[list[float]]:
    rows: list[list[float]] = segments.reshape(-1, 3).tolist()
    return rows


def _selected_segments(picking: Pickables, selection: tuple[str, int] | None) -> list[list[float]]:
    if selection is None or selection[0] == "control":
        return []
    if selection[0] == "branch":
        return _rows(picking.segments[picking.branches == selection[1]])
    return _rows(picking.pruned[picking.pruned_index == selection[1]])


def _points(picking: Pickables, selection: Any, root: int | None) -> dict[str, Any]:
    rows = {
        name: picking.controls[picking.kinds == kind].tolist()
        for name, kind in (("ends", END), ("junctions", JUNCTION), ("handles", HANDLE))
    }
    chosen = selection[1] if selection and selection[0] == "control" else None
    rows["selected"] = [] if chosen is None else [picking.controls[chosen].tolist()]
    rows["root"] = [] if root is None else [picking.controls[root].tolist()]
    return rows


def _controls(state: EditorState) -> NDArray[Any]:
    shape = state.document.shape
    assert shape is not None
    return np.asarray(shape.controls, float)


def _fk_root(state: EditorState) -> int | None:
    shape = state.document.shape
    if shape is None or shape.rotation != scp.FK or state.binding is None:
        return None
    return shape_stage.fk_root(state)
