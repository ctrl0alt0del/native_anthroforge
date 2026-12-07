"""Rotation vectors (axis times angle in radians) composed through unit quaternions."""

from typing import Any

import numpy as np
from numpy.typing import NDArray


def quaternion(vector: Any) -> NDArray[Any]:
    """The unit quaternion (w, x, y, z) of a rotation vector."""
    v = np.asarray(vector, float)
    angle = float(np.linalg.norm(v))
    if angle < 1e-12:
        return np.array([1.0, *(0.5 * v)])
    return np.array([np.cos(angle / 2), *(np.sin(angle / 2) * v / angle)])


def vector(q: Any) -> NDArray[Any]:
    """The rotation vector of a unit quaternion, with an angle of at most pi."""
    w, xyz = float(q[0]), np.asarray(q[1:], float)
    if w < 0:
        w, xyz = -w, -xyz
    size = float(np.linalg.norm(xyz))
    if size < 1e-12:
        return 2.0 * xyz
    result: NDArray[Any] = 2.0 * np.arctan2(size, w) * xyz / size
    return result


def product(a: Any, b: Any) -> NDArray[Any]:
    """The quaternion of rotation b followed by rotation a."""
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return np.array(
        [
            w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        ]
    )


def compose(turn: Any, rotation: Any) -> NDArray[Any]:
    """The rotation vector of rotation followed by turn, both in world space."""
    return vector(product(quaternion(turn), quaternion(rotation)))
