"""Viewport gestures of the graph SCP editor turned into previews: the mirror plane gizmo, a
dragged rest point and the control gizmo. Gizmo values are the shared transform gizmo's totals
since the press: a world move, a world turn in degrees about one axis, and scale factors along
the gizmo's axes."""

from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.application import graph_editor_shape as shape
from anthroforge.application.graph_editor import EditorState
from anthroforge.native.bone_mirror import Plane

MOVE, ROTATE, SCALE = "Move", "Rotate", "Scale"


def dragged_plane(plane: Plane, mode: str, values: Any) -> Plane:
    """Move keeps only the shift along the normal; Rotate turns the normal about the point."""
    v, point, normal = np.asarray(values, float), np.asarray(plane.point), np.asarray(plane.normal)
    if mode == ROTATE:
        turned = _rotate(np.radians(v[3:6]), normal)
        return Plane(plane.point, tuple((turned / np.linalg.norm(turned)).tolist()))
    moved = point + np.dot(v[0:3], normal) * normal
    return Plane(tuple(moved.tolist()), plane.normal)


def dragged_rest(start: Any, origin: Any, direction: Any, forward: Any) -> NDArray[Any] | None:
    """Where a view ray meets the screen plane through start; None when it runs along it."""
    p, o, d, f = (np.asarray(x, float) for x in (start, origin, direction, forward))
    along = float(np.dot(d, f))
    if abs(along) < 1e-9:
        return None
    result: NDArray[Any] = o + d * float(np.dot(p - o, f)) / along
    return result


def gesture_values(state: EditorState, control: int, mode: str, values: Any) -> NDArray[Any]:
    """Control values after a gizmo drag, symmetric on a mirrored graph."""
    v = np.asarray(values, float)
    if mode == MOVE:
        result = shape.moved(state, control, v[0:3])
    elif mode == ROTATE:
        result = shape.turned(state, control, np.radians(v[3:6]))
    else:
        result = shape.scaled(state, control, _scale_factors(v[6:9]))
    return shape.symmetric(state, result)


def _scale_factors(factors: NDArray[Any]) -> NDArray[Any]:
    """Gizmo axes are the node frame (tangent, width, thickness): the centre scales uniformly;
    there is no scale along the branch."""
    if np.allclose(factors, factors[0]):
        return np.array([factors[0], 1.0, 1.0])
    return np.array([1.0, factors[1], factors[2]])


def frame_quaternion(axes: Any) -> list[float]:
    """The gizmo orientation (w, x, y, z) whose x, y and z axes are a node frame's rows, made
    right-handed."""
    q = np.asarray(axes, float).T.copy()
    if np.linalg.det(q) < 0:
        q[:, 2] *= -1
    x, y, z, w = np.linalg.eigh(_bar_itzhack(q))[1][:, -1]
    return [float(c) for c in (np.sign(w) or 1.0) * np.array([w, x, y, z])]


def _bar_itzhack(q: NDArray[Any]) -> NDArray[Any]:
    """The symmetric matrix whose dominant eigenvector is the quaternion (x, y, z, w) of rotation
    matrix q (Bar-Itzhack's method; exact for an orthonormal q)."""
    (xx, xy, xz), (yx, yy, yz), (zx, zy, zz) = q
    return np.array(
        [
            [xx - yy - zz, yx + xy, zx + xz, zy - yz],
            [yx + xy, yy - xx - zz, zy + yz, xz - zx],
            [zx + xz, zy + yz, zz - xx - yy, yx - xy],
            [zy - yz, xz - zx, yx - xy, xx + yy + zz],
        ]
    )


def _rotate(vector: NDArray[Any], point: NDArray[Any]) -> NDArray[Any]:
    """point turned by a rotation vector (Rodrigues)."""
    angle = float(np.linalg.norm(vector))
    if angle < 1e-12:
        return point
    k = vector / angle
    result: NDArray[Any] = (
        point * np.cos(angle)
        + np.cross(k, point) * np.sin(angle)
        + k * np.dot(k, point) * (1 - np.cos(angle))
    )
    return result
