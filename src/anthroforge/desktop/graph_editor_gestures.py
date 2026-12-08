"""Viewport gestures of the graph SCP editor turned into previews: the mirror plane gizmo, a
handle slid along its branch and the control gizmo. Gizmo values are the shared transform gizmo's
totals since the press: a world move, a world turn in degrees about one axis, and scale factors
along the gizmo's axes."""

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


def slid_point(arrays: dict[str, Any], control: int, origin: Any, direction: Any) -> NDArray[Any]:
    """Where a dragged handle slides to: the point of its branch nearest the view ray, kept between
    its neighbouring controls as the slide rule keeps it."""
    branch = int(arrays["control_owner"][control])
    first, last = arrays["sample_offsets"][branch : branch + 2]
    samples = np.asarray(arrays["samples"][first:last], float)
    arc = np.asarray(arrays["arc"][first:last], float)
    low, high = _between(arrays, branch, control, 0.25 * (arc[1] - arc[0]))
    at = float(np.clip(_ray_arc(samples, arc, origin, direction), low, high))
    k = int(np.clip(np.searchsorted(arc, at), 1, len(arc) - 1))
    u = (at - arc[k - 1]) / max(arc[k] - arc[k - 1], 1e-12)
    result: NDArray[Any] = samples[k - 1] + u * (samples[k] - samples[k - 1])
    return result


def _between(
    arrays: dict[str, Any], branch: int, control: int, margin: float
) -> tuple[float, float]:
    first, last = arrays["control_offsets"][branch : branch + 2]
    ids, arcs = arrays["control_ids"][first:last], arrays["control_arc"][first:last]
    j = int(np.flatnonzero(ids == control)[0])
    return float(arcs[j - 1]) + margin, float(arcs[j + 1]) - margin


def _ray_arc(samples: NDArray[Any], arc: NDArray[Any], origin: Any, direction: Any) -> float:
    """Arc length of the polyline point nearest a ray, from each segment's closest points."""
    o, d = np.asarray(origin, float), np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    a, e = samples[:-1], samples[1:] - samples[:-1]
    w, ee, ed = a - o, np.einsum("ij,ij->i", e, e), e @ d
    ray = np.maximum(
        0.0, ((w @ d) * ee - ed * np.einsum("ij,ij->i", e, w)) / np.maximum(ee - ed**2, 1e-30)
    )
    u = np.clip((ray * ed - np.einsum("ij,ij->i", e, w)) / np.maximum(ee, 1e-30), 0.0, 1.0)
    gap = np.linalg.norm(a + u[:, None] * e - (o + ray[:, None] * d), axis=1)
    k = int(np.argmin(gap))
    return float(arc[k] + u[k] * (arc[k + 1] - arc[k]))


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
