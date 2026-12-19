"""Known edit maps for controlled replays. Lengths in mm."""
from dataclasses import dataclass

import numpy as np
from geometry import Review, unit


@dataclass(frozen=True)
class Affine:
    linear: np.ndarray
    offset: np.ndarray

    def apply(self, points):
        return points @ self.linear.T + self.offset

    def inverse_rays(self, points, normals):
        if np.linalg.det(self.linear) <= 0 or np.linalg.cond(self.linear) > 1e8:
            raise Review("Invalid carrier transform")
        inverse = np.linalg.inv(self.linear)
        return (points - self.offset) @ inverse.T, unit(normals @ inverse.T)

    def common_similarity(self, other):
        same = np.array_equal(self.linear, other.linear)
        same = same and np.array_equal(self.offset, other.offset)
        metric = self.linear.T @ self.linear
        uniform = np.array_equal(metric, metric[0, 0] * np.eye(3))
        return same and uniform and np.linalg.det(self.linear) > 0


def mapping(edit, pivot, number):
    identity = Affine(np.eye(3), np.zeros(3))
    if edit in ("rest", "return"):
        return identity, identity
    if edit in ("slide", "move"):
        t = [2., 0., 0.] if edit == "slide" else [2., -1., 3.]
        moved = Affine(np.eye(3), np.array(t))
        return (identity if edit == "slide" else moved), moved
    if edit not in ("scale", "widen"):
        raise ValueError(edit)
    widen = [1.08, 1.04 if number == 1 else 1., 1.]
    linear = np.eye(3) * 1.05 if edit == "scale" else np.diag(widen)
    moved = Affine(linear, pivot - linear @ pivot)
    return moved, moved
