"""Fixed world-space weights for the captured contributing surface frames."""

from typing import Any

import numpy as np


def world_vertices(source: Any) -> Any:
    matrix = np.asarray(source.frame).reshape(4, 4)
    return source.mesh.array(0) @ matrix[:3, :3].T + matrix[:3, 3]


def anchors(vertices: Any, bindings: Any) -> Any:
    corners = vertices[bindings[:, :3].astype(np.intp)]
    return np.einsum("nkj,nk->nj", corners, bindings[:, 3:6])


def distances(source: Any, bindings: Any, points: Any) -> Any:
    return np.linalg.norm(anchors(world_vertices(source), bindings) - points, axis=1)


def inverse_square(point_ids: Any, distances: Any) -> Any:
    if not np.isfinite(distances).all() or np.any(distances < 0):
        raise ValueError("Attachment distances must be finite and nonnegative.")
    nearest = np.full(int(point_ids.max()) + 1, np.inf)
    np.minimum.at(nearest, point_ids, distances)
    ratios = np.divide(nearest[point_ids], distances, out=np.ones_like(distances, dtype=float),
                       where=distances > 0)
    return ratios ** 2
