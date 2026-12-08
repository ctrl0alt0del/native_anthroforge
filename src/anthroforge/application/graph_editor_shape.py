"""Shape-stage operations of the graph SCP editor (specification §6): control values, local and
FK rotation, the FK root and the surface settings.

A gesture previews through preview() while it runs and commits once through set_controls();
moved(), turned(), scaled() and reset() give the values of the window's gestures. On a
mirrored graph every change writes each twin with the reflected value (§5.3), and an FK turn at a
midline control keeps only its turn about the plane normal.
"""

from dataclasses import replace
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.native import bone_skin

from . import graph_mirroring as mirroring
from . import graph_scp as scp
from . import graph_shape
from .graph_editor import EditorState, Session, bound, working_mesh
from .rotation_vectors import compose


def preview(state: EditorState, controls: Any) -> NDArray[Any]:
    """The deformed surface for control values, without a new step."""
    return _binding(state).deform(symmetric(state, controls))


def set_controls(state: EditorState, controls: Any) -> EditorState:
    values = symmetric(state, controls)
    document = replace(state.document, shape=replace(_shape(state), controls=values))
    return replace(state, document=document, shaped=_binding(state).deform(values))


def fk_root(state: EditorState) -> int:
    """The FK root: the user's choice, else the control at the graph centre."""
    graph = state.document.graph
    if graph is not None and graph.fk_root is not None:
        return graph.fk_root
    return bone_skin.fk_root(_binding(state).graph)


def fk_rotate(state: EditorState, control: int, rotation: Any) -> NDArray[Any]:
    """Control values after an FK turn (world rotation vector) at control, for preview or
    set_controls. Refused inside a loop."""
    built = _binding(state).graph
    if bone_skin.in_loop(built)[control]:
        raise ValueError("FK rotation is unavailable inside a loop of the graph.")
    turn = _midline_turn(state, control, np.asarray(rotation, float))
    return bone_skin.fk_rotate(built, _shape(state).controls, control, turn, fk_root(state))


def moved(state: EditorState, control: int, delta: Any) -> NDArray[Any]:
    """Control values with control displaced by a world vector, for preview or set_controls."""
    values = _values(state, control)
    values[control, 0:3] += np.asarray(delta, float)
    return values


def turned(state: EditorState, control: int, turn: Any) -> NDArray[Any]:
    """Control values after a world rotation vector at control, local or FK by the rotation mode."""
    if _shape(state).rotation == scp.FK:
        return fk_rotate(state, control, turn)
    values = _values(state, control)
    values[control, 3:6] = compose(turn, values[control, 3:6])
    return values


def scaled(state: EditorState, control: int, factors: Any) -> NDArray[Any]:
    """Control values with the uniform, width and thickness scales of control multiplied."""
    values = _values(state, control)
    values[control, 6:9] *= np.asarray(factors, float)
    return values


def reset(state: EditorState, control: int | None = None) -> NDArray[Any]:
    """Control values with one control, or all of them, back at rest."""
    if control is None:
        return bone_skin.rest_controls(len(_shape(state).controls))
    values = _values(state, control)
    values[control] = bone_skin.REST_CONTROL
    return values


def set_rotation_mode(state: EditorState, mode: str) -> EditorState:
    if mode not in (scp.LOCAL, scp.FK):
        raise ValueError(f"Unknown rotation mode {mode!r}.")
    return replace(
        state, document=replace(state.document, shape=replace(_shape(state), rotation=mode))
    )


def set_fk_root(state: EditorState, control: int | None) -> EditorState:
    """Choose the FK root, or None for the automatic one."""
    graph, count = state.document.graph, len(_shape(state).controls)
    if graph is None or (control is not None and not 0 <= control < count):
        raise ValueError("The FK root must be a control of the graph.")
    root = None if control is None else int(control)
    return replace(state, document=replace(state.document, graph=replace(graph, fk_root=root)))


def set_surface(
    session: Session, state: EditorState, settings: graph_shape.SurfaceSettings
) -> EditorState:
    """New face count or smoothing; the shape edits stay."""
    working = state.document.preparation.working
    if working is None:
        raise ValueError("The surface needs a prepared working mesh.")
    rest = graph_shape.rest_surface(working_mesh(session.engine, working), settings)
    shape = replace(_shape(state), surface=settings, rest=rest)
    return bound(replace(state, document=replace(state.document, shape=shape)))


def symmetric(state: EditorState, controls: Any) -> NDArray[Any]:
    """Control values as set_controls stores them: on a mirrored graph each changed control's
    twin gets the reflected value and midline controls stay on the plane."""
    before = _shape(state).controls
    values = np.array(controls, float)
    if values.shape != before.shape:
        raise ValueError(f"Expected control values of shape {before.shape}.")
    graph, mirror = state.document.graph, state.document.preparation.mirror
    if graph is None or not graph.mirrored or mirror is None:
        return values
    return mirroring.symmetrize(mirror.plane, graph.twins, before, values)


def _midline_turn(state: EditorState, control: int, rotation: NDArray[Any]) -> NDArray[Any]:
    graph, mirror = state.document.graph, state.document.preparation.mirror
    if graph is None or not graph.mirrored or mirror is None or graph.twins is None:
        return rotation
    if int(graph.twins[control]) != control:
        return rotation
    normal = np.asarray(mirror.plane.normal, float)
    result: NDArray[Any] = np.dot(rotation, normal) * normal
    return result


def _values(state: EditorState, control: int) -> NDArray[Any]:
    values = np.array(_shape(state).controls, float)
    if not 0 <= control < len(values):
        raise ValueError("No such control in the graph.")
    return values


def _shape(state: EditorState) -> scp.ShapeState:
    if state.document.shape is None:
        raise ValueError("The bone has no shape yet.")
    return state.document.shape


def _binding(state: EditorState) -> bone_skin.Binding:
    if state.binding is None:
        raise ValueError("The surface is not bound to the graph.")
    return state.binding
