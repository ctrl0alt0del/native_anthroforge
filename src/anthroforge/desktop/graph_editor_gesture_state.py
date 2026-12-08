"""Gestures in progress in the graph SCP editor: the plane gizmo (Preparation), a dragged rest
point (Graph) and the control gizmo or a typed control value (Shape).

A drag previews without touching the history and commits once on release through the panel's
request(), so each gesture is one undo step and Esc restores the committed state.
"""

from typing import Any

import numpy as np
from PySide6.QtCore import QObject, Slot

from anthroforge.application import graph_editor_preparation as preparation
from anthroforge.application import graph_editor_shape as shape
from anthroforge.application.graph_editor import EditorState
from anthroforge.native.bone_mirror import Plane, Residual

from . import graph_editor_gestures as gestures
from .graph_editor_scene import GRAPH, HANDLE, JUNCTION, PREPARATION, SHAPE
from .graph_editor_status import MM


class GestureState(QObject):
    def __init__(self, panel: Any) -> None:
        super().__init__(panel)
        self.panel = panel
        self.residuals: tuple[Any, Residual | None] = (None, None)

    @property
    def view(self) -> Any:
        return self.panel.view

    def cancel(self) -> None:
        """Drop any preview; the committed state shows again."""
        self.view.plane = self.view.controls = self.view.shaped = self.view.rest = None

    # Mirror plane ---------------------------------------------------------------------------

    @Slot(str, "QVariantList")
    def dragPlane(self, mode: str, values: list[float]) -> None:
        mirror = self._mirror()
        if mirror is not None:
            self.view.plane = gestures.dragged_plane(mirror.plane, mode, values)
            self.panel._publish()

    @Slot(bool)
    def endPlane(self, cancel: bool) -> None:
        mirror, plane = self._mirror(), self.view.plane
        self.cancel()
        if cancel or mirror is None or plane is None:
            self.panel._publish()
            return
        self.panel.request("placeMirror", self._placement(plane, mirror.side))

    @Slot(float, float)
    def setPlane(self, offset: float, side: float) -> None:
        """Shift the plane along its normal by offset millimetres, or choose its source side."""
        mirror = self._mirror()
        if mirror is not None:
            point = np.asarray(mirror.plane.point) + offset / MM * np.asarray(mirror.plane.normal)
            self.panel.request(
                "placeMirror", self._placement(Plane(tuple(point), mirror.plane.normal), int(side))
            )

    def _placement(self, plane: Plane, side: int) -> dict[str, Any]:
        return dict(point=list(plane.point), normal=list(plane.normal), side=side)

    def _mirror(self) -> Any:
        current = self.panel.current
        return None if current is None else current.document.preparation.mirror

    def residual(self, state: EditorState) -> Residual | None:
        """The residual of the shown plane, cached per plane and working mesh."""
        mirror, working = state.document.preparation.mirror, state.document.preparation.working
        plane = self.view.plane or (mirror.plane if mirror is not None else None)
        if plane is None or working is None:
            return None
        key = self.residuals[0]
        if key is None or key[0] is not plane or key[1] is not working:
            value = preparation.mirror_residual(self.panel.session, state, plane)
            self.residuals = ((plane, working), value)
        return self.residuals[1]

    # Rest points ----------------------------------------------------------------------------

    @Slot("QVariantList", "QVariantList", "QVariantList")
    def dragRest(self, origin: list[float], direction: list[float], forward: list[float]) -> None:
        control = self._movable()
        if control is None:
            return
        start = self.panel.current.built.arrays["control_points"][control]
        target = gestures.dragged_rest(start, origin, direction, forward)
        if target is not None:
            self.view.rest = (control, target)
            self.panel._publish()

    @Slot(bool)
    def endRest(self, cancel: bool) -> None:
        rest = self.view.rest
        self.cancel()
        if cancel or rest is None:
            self.panel._publish()
            return
        self.panel.request("moveRest", dict(control=rest[0], target=rest[1].tolist()))

    def _movable(self) -> int | None:
        """The selected junction or handle in the Graph stage; graph ends cannot move."""
        current, selection = self.panel.current, self.view.selection
        if self.view.stage != GRAPH or current is None or current.built is None:
            return None
        if selection is None or selection[0] != "control":
            return None
        kind = int(current.built.arrays["control_kind"][selection[1]])
        return selection[1] if kind in (JUNCTION, HANDLE) else None

    # Controls -------------------------------------------------------------------------------

    @Slot(str, "QVariantList")
    def dragControl(self, mode: str, values: list[float]) -> None:
        control, current = self._control(), self.panel.current
        if control is None:
            return
        try:
            self.view.controls = gestures.gesture_values(current, control, mode, values)
        except ValueError as error:
            self.panel.error = str(error)
            self.cancel()
        else:
            self.view.shaped = current.binding.deform(self.view.controls)
        self.panel._publish()

    @Slot(bool)
    def endControl(self, cancel: bool) -> None:
        values = self.view.controls
        self.cancel()
        if cancel or values is None:
            self.panel._publish()
            return
        self.panel.request("controls", dict(values=values))

    @Slot(int, float)
    def setValue(self, field: int, value: float) -> None:
        """Type one value of the selected control: offset (mm), rotation (degrees) or a scale."""
        control, current = self._control(), self.panel.current
        if control is None:
            return
        values = np.array(current.document.shape.controls, float)
        values[control, field] = (
            value / MM if field < 3 else np.radians(value) if field < 6 else value
        )
        self.panel.request("controls", dict(values=values))

    @Slot()
    def resetControl(self) -> None:
        control = self._control()
        if control is not None:
            self.panel.request("controls", dict(values=shape.reset(self.panel.current, control)))

    @Slot()
    def resetAll(self) -> None:
        if self.panel.current is not None and self.panel.current.binding is not None:
            self.panel.request("controls", dict(values=shape.reset(self.panel.current)))

    def _control(self) -> int | None:
        current, selection = self.panel.current, self.view.selection
        if self.view.stage != SHAPE or current is None or current.binding is None:
            return None
        return selection[1] if selection is not None and selection[0] == "control" else None

    # Gizmo ----------------------------------------------------------------------------------

    def gizmo(self, state: EditorState | None) -> dict[str, Any]:
        """Where the viewport draws the gizmo and the modes it offers."""
        if state is None:
            return dict(visible=False)
        if self.view.stage == PREPARATION:
            return self._plane_gizmo(state)
        control = self._control()
        if control is None:
            return dict(visible=False)
        return self._control_gizmo(state, control)

    def _plane_gizmo(self, state: EditorState) -> dict[str, Any]:
        mirror = state.document.preparation.mirror
        plane = self.view.plane or (mirror.plane if mirror is not None else None)
        if plane is None:
            return dict(visible=False)
        return dict(visible=True, center=list(plane.point), modes=["Move", "Rotate"], frame=None)

    def _control_gizmo(self, state: EditorState, control: int) -> dict[str, Any]:
        assert state.binding is not None and state.document.shape is not None
        values = (
            self.view.controls if self.view.controls is not None else state.document.shape.controls
        )
        rest = np.asarray(state.binding.graph.arrays["control_points"][control], float)
        frame = gestures.frame_quaternion(state.binding.axes()[control])
        center = (rest + np.asarray(values[control][0:3], float)).tolist()
        return dict(visible=True, center=center, modes=["Move", "Rotate", "Scale"], frame=frame)
