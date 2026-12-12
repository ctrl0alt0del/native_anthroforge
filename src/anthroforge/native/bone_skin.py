"""Graph skinning of graph SCP surfaces: bind points to a built graph, deform by control values.

FK edits turn a control and everything downstream of it, away from the bone's FK root, and return
plain control values like any other edit."""

import ctypes as c
from typing import Any, NamedTuple

import numpy as np
from numpy.typing import NDArray

from .bone_graph import BuiltGraph
from .mesh import INT64, D, GeometryEngine, U, doubles, pointer

# One control value row: displacement, rotation vector (axis times radians, world space), uniform
# scale, and width and thickness factors along the control's node frame (see Binding.axes).
CONTROL_FIELDS = ("dx", "dy", "dz", "rx", "ry", "rz", "scale", "width", "thickness")
REST_CONTROL = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
BYTES = c.POINTER(c.c_uint8)
FRAME_DOUBLES = 17  # Rest point, deformed point, rotation (3 x 3 rows), width, thickness.


class SampleFrames(NamedTuple):
    """Graph frames per global sample: rest and deformed points, the rotation from rest to
    deformed (applied as rotation @ vector) and the effective width and thickness factors."""

    rest: NDArray[Any]
    current: NDArray[Any]
    rotation: NDArray[Any]
    width: NDArray[Any]
    thickness: NDArray[Any]


def rest_controls(count: int) -> NDArray[Any]:
    return np.tile(np.array(REST_CONTROL), (count, 1))


def configure(engine: GeometryEngine) -> None:
    engine.bind("af_bone_skin_bind", [U, D, c.c_int64, INT64, c.c_double], U)
    surface = [U, D, c.c_int64, INT64, c.c_double, INT64, c.c_int64]
    engine.bind("af_bone_skin_bind_surface", surface, U)
    engine.bind("af_bone_skin_sizes", [U, INT64])
    engine.bind("af_bone_skin_copy", [U, INT64, D, INT64, INT64, D])
    engine.bind("af_bone_skin_axes", [U, D])
    engine.bind("af_bone_skin_deform", [U, D, c.c_int64, D])
    engine.bind("af_bone_skin_release", [U], None)
    engine.bind("af_bone_skin_frames", [U, D, c.c_int64, D])
    _configure_fk(engine)


def _configure_fk(engine: GeometryEngine) -> None:
    engine.bind("af_bone_skin_fk_root", [U, INT64])
    engine.bind("af_bone_skin_in_loop", [U, BYTES])
    fk_arguments = [U, D, c.c_int64, c.c_int64, c.c_int64, D, D]
    engine.bind("af_bone_skin_fk_rotate", fk_arguments)


def frames(graph: BuiltGraph, controls: Any) -> SampleFrames:
    """The graph frames the skinning uses, per global sample, for control values."""
    values = doubles(controls).reshape(-1, len(CONTROL_FIELDS))
    output = np.empty((len(graph.arrays["samples"]), FRAME_DOUBLES))
    status = graph.engine.library.af_bone_skin_frames(
        graph.handle, pointer(values), len(values), pointer(output)
    )
    graph.engine.check(status)
    rotation = output[:, 6:15].reshape(-1, 3, 3)
    return SampleFrames(output[:, :3], output[:, 3:6], rotation, output[:, 15], output[:, 16])


def fk_root(graph: BuiltGraph) -> int:
    """The default FK root: the control at the graph centre."""
    root = np.zeros(1, np.int64)
    status = graph.engine.library.af_bone_skin_fk_root(graph.handle, root.ctypes.data_as(INT64))
    graph.engine.check(status)
    return int(root[0])


def in_loop(graph: BuiltGraph) -> NDArray[np.bool_]:
    """Per control: whether it lies on a loop of the graph, where FK rotation is unavailable."""
    flags = np.zeros(len(graph.arrays["control_kind"]), np.uint8)
    status = graph.engine.library.af_bone_skin_in_loop(graph.handle, flags.ctypes.data_as(BYTES))
    graph.engine.check(status)
    return flags.astype(bool)


def fk_rotate(
    graph: BuiltGraph, controls: Any, control: int, rotation: Any, root: int | None = None
) -> NDArray[Any]:
    """New control values after an FK rotation (world rotation vector) at control."""
    values = doubles(controls).reshape(-1, len(CONTROL_FIELDS))
    turn = doubles(rotation).reshape(3)
    output: NDArray[Any] = np.empty_like(values)
    fixed = fk_root(graph) if root is None else root
    status = graph.engine.library.af_bone_skin_fk_rotate(
        graph.handle, pointer(values), len(values), control, fixed, pointer(turn), pointer(output)
    )
    graph.engine.check(status)
    return output


class Binding:
    """Points bound to a built graph; keeps the graph alive while bound."""

    def __init__(
        self,
        graph: BuiltGraph,
        points: Any,
        source: Any,
        blend: float = 0.035,
        *,
        triangles: Any = None,
    ):
        self.graph, self.engine = graph, graph.engine
        self.points = doubles(points).reshape(-1, 3)
        self.handle = self._bind(source, blend, triangles)
        self.engine.check(not self.handle)

    def _bind(self, source: Any, blend: float, triangles: Any) -> int:
        owners = np.ascontiguousarray(source, dtype=np.int64).reshape(-1)
        if len(owners) != len(self.points):
            raise ValueError("Each bound point needs its source vertex.")
        indices = owners.ctypes.data_as(INT64)
        args = (self.graph.handle, pointer(self.points), len(owners), indices, blend)
        library = self.engine.library
        if triangles is None:
            return int(library.af_bone_skin_bind(*args))
        faces = np.ascontiguousarray(triangles, dtype=np.int64).reshape(-1, 3)
        corners = faces.ctypes.data_as(INT64)
        return int(library.af_bone_skin_bind_surface(*args, corners, len(faces)))

    def __del__(self) -> None:
        if getattr(self, "handle", 0):
            self.engine.library.af_bone_skin_release(self.handle)

    def anchors(self) -> tuple[NDArray[Any], NDArray[Any]]:
        branch, arc = np.empty(len(self.points), np.int64), np.empty(len(self.points))
        status = self.engine.library.af_bone_skin_copy(
            self.handle, branch.ctypes.data_as(INT64), pointer(arc), None, None, None
        )
        self.engine.check(status)
        return branch, arc

    def axes(self) -> NDArray[Any]:
        """Node frame per graph control: rest tangent, width axis and thickness axis rows."""
        output: NDArray[Any] = np.empty((len(self.graph.arrays["control_kind"]), 3, 3))
        self.engine.check(self.engine.library.af_bone_skin_axes(self.handle, pointer(output)))
        return output

    def deform(self, controls: Any) -> NDArray[Any]:
        """controls: one row of CONTROL_FIELDS per graph control."""
        values = doubles(controls).reshape(-1, len(CONTROL_FIELDS))
        output: NDArray[Any] = np.empty_like(self.points)
        status = self.engine.library.af_bone_skin_deform(
            self.handle, pointer(values), len(values), pointer(output)
        )
        self.engine.check(status)
        return output
