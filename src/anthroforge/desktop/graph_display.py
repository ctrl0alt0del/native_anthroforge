"""Graph SCP graphs in the main viewport (specification_052 §4.2): a tree-row toggle shows a
bone's graph, as in the editor's Shape stage, and its controls can be picked and edited with the
workbench gizmo. Several bones can show their graphs at once.

A gizmo drag is one transaction of `graph.controls.set` commands, so a finished drag is one undo
step and Esc restores. Gizmo totals arrive in world space and are turned into the bone's own
frame here; the values come from graph_control_edits, as in the editor.
"""

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import NDArray
from PySide6.QtCore import Property, QObject, Signal, Slot

from anthroforge.application import graph_control_edits as edits
from anthroforge.application import graph_control_keys as control_keys
from anthroforge.application import graph_hooks, graph_skin_cache, property_guards
from anthroforge.application import property_graph_controls as channels
from anthroforge.application.object_frames import Frames
from anthroforge.core.graph_controls import parse
from anthroforge.core.numeric_properties import PropertyRef
from anthroforge.native import components, scene

from . import graph_editor_gestures as gestures
from .graph_editor_picking import point_gaps

KINDS = (("ends", 0), ("junctions", 1), ("handles", 2))


@dataclass(frozen=True)
class Shown:
    """One bone's displayed graph in world space."""

    entity: str
    keys: tuple[Any, ...]
    kinds: NDArray[Any]
    points: NDArray[Any]  # World control points.
    segments: NDArray[Any]  # World segment end pairs.
    origin: NDArray[Any]
    linear: NDArray[Any]  # Columns: the bone frame's axes in world space.
    axes: NDArray[Any]  # Node frame rows per control, in the bone's frame.


@dataclass
class Gesture:
    entity: str
    control: int
    mode: str
    edit: edits.ControlEdit
    linear: NDArray[Any]
    sent: set[int] = field(default_factory=set)


class GraphDisplay(QObject):
    changed = Signal()

    def __init__(self, controller: Any) -> None:
        super().__init__(controller)
        self.controller = controller
        self.shown: list[str] = []
        self.selected: tuple[str, str] | None = None
        self.gesture: Gesture | None = None
        self.graphs: dict[str, Shown] = {}
        self._key: Any = None

    @Property("QVariantList", notify=changed)
    def shownIds(self) -> list[str]:
        return list(self.shown)

    @Property(bool, notify=changed)
    def active(self) -> bool:
        return self.selected is not None

    @Property("QVariantMap", notify=changed)
    def scene(self) -> dict[str, Any]:
        return scene_data(list(self.graphs.values()), self.selected)

    @Property("QVariantMap", notify=changed)
    def transformData(self) -> dict[str, Any]:
        try:
            return transform_data(self.controller.session, self.graphs, self.selected)
        except ValueError:
            return {}

    @Slot(str)
    def toggle(self, entity: str) -> None:
        shown = [e for e in self.shown if e != entity]
        self.show(shown if entity in self.shown else [*shown, entity])

    def show(self, entities: list[str]) -> None:
        self.shown = list(entities)
        if self.selected and self.selected[0] not in self.shown:
            self.selected = None
        self.synchronize(force=True)

    @Slot("QVariantList", "QVariantList", float, bool, result=bool)
    @Slot("QVariantList", "QVariantList", float, bool, bool, result=bool)
    def pick(self, origin: Any, direction: Any, tolerance: float, select: bool,
             perspective: bool = False) -> bool:
        """Select the shown control nearest the ray within tolerance; a miss clears the choice."""
        hit = nearest(list(self.graphs.values()), origin, direction, tolerance, perspective)
        if select and self.controller.graph_picker.offer(hit):
            return True
        if select and hit != self.selected:
            self.selected = hit
            self.changed.emit()
        return hit is not None

    @Slot()
    def clear(self) -> None:
        if self.selected is not None:
            self.selected = None
            self.changed.emit()

    def synchronize(self, force: bool = False) -> None:
        session = self.controller.session
        key = (session.document, tuple(self.shown), self.selected)
        if not force and key == self._key:
            return
        self._key = key
        self.shown = [e for e in self.shown if e in session.document.index.entities]
        self.graphs = displayed(session, self.shown)
        if self.selected and not present(self.graphs, self.selected):
            self.selected = None
        self.changed.emit()

    # Gizmo gesture --------------------------------------------------------------------------

    def begin(self, mode: str) -> None:
        if self.selected is None or self.selected[0] not in self.graphs:
            raise ValueError("Select a graph control to transform.")
        entity, text = self.selected
        session = self.controller.session
        session.editable(entity)
        edit = edits.capture(session, entity)
        control = edit.keys.index(parse(text))
        session.begin()
        self.gesture = Gesture(entity, control, mode, edit, self.graphs[entity].linear)

    def delta(self, values: Any) -> None:
        gesture = self.gesture
        if gesture is None or self.controller.session.history.before is None:
            return
        amount = local_amount(gesture.mode, values, gesture.linear)
        rows = edits.gesture(gesture.edit, gesture.control, gesture.mode, amount)
        moved = np.flatnonzero(np.any(rows != gesture.edit.values, axis=1))
        gesture.sent.update(int(k) for k in moved)
        written = {gesture.edit.keys[k].text(): rows[k].tolist() for k in sorted(gesture.sent)}
        arguments = dict(entity=gesture.entity, controls=written)
        self.controller.run("graph.controls.set", arguments, refresh=self.refresh_drag)

    def refresh_drag(self) -> None:
        """Move the overlay now. The normal desktop tick refreshes the scene and inspectors."""
        self.controller.session.scheduler.dispatch_ready()
        self.synchronize()

    def end(self, cancel: bool) -> None:
        self.gesture = None
        if self.controller.session.history.before is not None:
            self.controller.run("cancel" if cancel else "commit", {})

    def rebase(self, mode: str = "") -> None:
        """Start the running gesture again from the current values, as the gizmo restarts."""
        gesture = self.gesture
        if gesture is not None:
            gesture.edit = edits.capture(self.controller.session, gesture.entity)
            gesture.mode, gesture.sent = mode or gesture.mode, set()


def present(graphs: dict[str, Shown], selected: tuple[str, str]) -> bool:
    """Whether the selected control is still shown: an edit can remove the control itself."""
    graph = graphs.get(selected[0])
    return graph is not None and parse(selected[1]) in graph.keys


def displayed(session: Any, entities: list[str]) -> dict[str, Shown]:
    result = {}
    for entity in entities:
        try:
            result[entity] = shown(session, entity)
        except (KeyError, ValueError):
            continue  # Not built yet, or no longer a graph SCP: nothing to draw.
    return result


def shown(session: Any, entity: str) -> Shown:
    item = session.document.entity(entity)
    value = item.construction
    if value is None or item.primitive is None:
        raise ValueError("Not a graph SCP.")
    asset = session.assets[item.primitive.source]
    arrays = graph_skin_cache.built(session.engine, asset, value).arrays
    local = arrays["control_points"] + hooked_offsets(session, item)
    origin, linear = affine(session, item)
    points = origin + local @ linear.T
    axes = graph_skin_cache.binding(session.engine, asset, value).axes()
    segments = control_segments(arrays, points)
    kinds = arrays["control_kind"]
    return Shown(entity, value.keys, kinds, points, segments, origin, linear, axes)


def hooked_offsets(session: Any, item: Any) -> NDArray[Any]:
    """Each control's displacement where its hooks put it, as skinning and joints read it."""
    value = graph_hooks.hooked(session.engine, session.document, item, session.assets).construction
    if value is None:
        raise ValueError("Not a graph SCP.")
    return control_keys.dense(value.keys, value.controls)[:, 0:3]


def affine(session: Any, item: Any) -> tuple[NDArray[Any], NDArray[Any]]:
    """The bone geometry frame as an origin and the world images of its unit axes (columns)."""
    world = Frames(session.engine, session.document).world(item.id)
    frame = scene.geometry_matrix(session.engine, world, item.geometry_offset)
    corners = components.transformed(session.engine, np.vstack([np.zeros(3), np.eye(3)]), frame)
    return corners[0], (corners[1:] - corners[0]).T


def control_segments(arrays: dict[str, Any], points: NDArray[Any]) -> NDArray[Any]:
    offsets, ids = arrays["control_offsets"], arrays["control_ids"]
    pairs = []
    for branch in range(len(offsets) - 1):
        run = points[ids[offsets[branch] : offsets[branch + 1]]]
        pairs.extend(np.stack([run[:-1], run[1:]], axis=1))
    return np.asarray(pairs, float).reshape(-1, 2, 3)


def scene_data(graphs: list[Shown], selected: tuple[str, str] | None) -> dict[str, Any]:
    result: dict[str, Any] = {name: [] for name, _ in KINDS}
    result["lines"], result["selected"] = [], []
    for graph in graphs:
        result["lines"].extend(graph.segments.reshape(-1, 3).tolist())
        for name, kind in KINDS:
            result[name].extend(graph.points[graph.kinds == kind].tolist())
        if selected and selected[0] == graph.entity:
            index = graph.keys.index(parse(selected[1]))
            result["selected"].append(graph.points[index].tolist())
    return result


def nearest(
    graphs: list[Shown], origin: Any, direction: Any, tolerance: float, perspective: bool = False
) -> tuple[str, str] | None:
    """The control nearest a ray within tolerance, as (entity, key text); in front of the eye."""
    o, d = np.asarray(origin, float), np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    best: tuple[float, tuple[str, str] | None] = (tolerance, None)
    for graph in graphs:
        gap = point_gaps(graph.points, o, d, perspective)
        k = int(np.argmin(gap)) if len(gap) else -1
        if k >= 0 and gap[k] <= best[0]:
            best = (float(gap[k]), (graph.entity, graph.keys[k].text()))
    return best[1]


def transform_data(
    session: Any, graphs: dict[str, Shown], selected: tuple[str, str] | None
) -> dict[str, Any]:
    """What the workbench gizmo needs: the control's world position and node frame."""
    if selected is None or selected[0] not in graphs:
        return {}
    graph, (entity, text) = graphs[selected[0]], selected
    index = graph.keys.index(parse(text))
    axes = graph.axes[index] @ orthonormal(graph.linear).T
    return dict(
        id="graphControl",
        trs=[*graph.points[index].tolist(), 0, 0, 0, 1, 1, 1],
        quaternion=gestures.frame_quaternion(axes),
        transformable=True,
        readonly=readonly(session, entity, text),
    )


def readonly(session: Any, entity: str, text: str) -> bool:
    """Held by the editor, outside the editable scope, or with a driven channel."""
    if entity in session.graph_holds:
        return True
    try:
        session.editable(entity)
    except ValueError:
        return True
    paths = ((*channels.ROOT, text, name) for name in channels.FIELDS)
    return any(property_guards.driven(session.document, PropertyRef(entity, p)) for p in paths)


def local_amount(mode: str, values: Any, linear: NDArray[Any]) -> NDArray[Any]:
    """Gizmo totals in the bone's frame: a move, a rotation vector (radians) or scale factors."""
    v = np.asarray(values, float)
    if mode == edits.MOVE:
        result: NDArray[Any] = np.linalg.solve(linear, v[0:3])
        return result
    if mode == edits.ROTATE:
        q = orthonormal(linear)
        turn: NDArray[Any] = float(np.sign(np.linalg.det(q))) * (q.T @ np.radians(v[3:6]))
        return turn
    return gestures.scale_factors(v[6:9])


def orthonormal(linear: NDArray[Any]) -> NDArray[Any]:
    """The rotation (or reflection) part of a frame's linear map (polar decomposition)."""
    u, _, vt = np.linalg.svd(linear)
    result: NDArray[Any] = u @ vt
    return result
