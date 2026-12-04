"""Capture additional indexed-vertex frames from each contributing physical surface."""

from typing import Any

import numpy as np

from anthroforge.native import point_attachments

from . import guide_attachment_weights as weights

RADIUS_FRACTION = 0.5


def radius(mesh: Any, primary: Any, selected: Any) -> float:
    ids = primary["point_ids"][selected]
    owned = ids[primary["weights"][selected] == 1]
    triangles = mesh.array(3)
    patch = triangles[np.isin(triangles, owned if len(owned) else ids).any(axis=1)]
    edges = np.vstack((patch[:, [0, 1]], patch[:, [1, 2]], patch[:, [2, 0]]))
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    a, b = mesh.array(0)[edges].transpose(1, 0, 2)
    return float(RADIUS_FRACTION * np.median(np.linalg.norm(a - b, axis=1)))


def neighbors(vertices: Any, used: Any, points: Any, limit: float) -> Any:
    ordered = used[np.argsort(vertices[used, 0], kind="stable")]
    x = vertices[ordered, 0]
    left = np.searchsorted(x, np.nextafter(points[:, 0] - limit, -np.inf))
    right = np.searchsorted(x, np.nextafter(points[:, 0] + limit, np.inf), side="right")
    pairs: list[tuple[int, int]] = []
    for i, (first, last) in enumerate(zip(left, right, strict=True)):
        choices = ordered[first:last]
        distances = np.linalg.norm(vertices[choices] - points[i], axis=1)
        pairs.extend((i, vertex) for vertex in np.sort(choices[distances <= limit]))
    return np.asarray(pairs, dtype=np.intp).reshape(-1, 2).T


def distinct(source: Any, primary: Any, selected: Any, limit: float) -> Any:
    vertices = weights.world_vertices(source)
    points = primary["references"][selected]
    used = np.unique(source.mesh.array(3))
    rows, indices = neighbors(vertices, used, points, limit)
    anchors = weights.anchors(vertices, primary["bindings"][selected])
    keep = np.linalg.norm(vertices[indices] - anchors[rows], axis=1) > 1e-10
    distances = np.linalg.norm(vertices[indices[keep]] - points[rows[keep]], axis=1)
    return selected[rows[keep]], indices[keep], np.maximum(0, 1 - distances / limit)


def vertex_records(source: Any, indices: Any) -> Any:
    faces = source.mesh.array(3)
    # Match the winding of the physical surface used to build the guide.
    if np.linalg.det(np.asarray(source.frame).reshape(4, 4)[:3, :3]) < 0:
        faces = faces[:, ::-1]
    first = np.full(source.mesh.counts[0], len(faces), np.intp)
    np.minimum.at(first, faces.ravel(), np.repeat(np.arange(len(faces)), 3))
    records = np.zeros((len(indices), 28))
    records[:, :3] = faces[first[indices]]
    records[:, 3:6] = records[:, :3] == indices[:, None]
    return records


def bind(request: Any, source: Any, indices: Any, points: Any) -> Any:
    records = vertex_records(source, indices)
    frames = point_attachments.resolve(request.engine, [source.mesh.handle], [source.frame],
                                       np.zeros(len(indices), np.int32), records, request.cancel)
    frames = frames.reshape(-1, 4, 4)
    records[:, 15:18] = np.einsum("nji,nj->ni", frames[:, :3, :3], points - frames[:, :3, 3])
    return records


def batches(request: Any, mesh: Any, primary: Any, sources: Any) -> Any:
    for target, source in enumerate(sources):
        selected = np.flatnonzero(primary["targets"] == target)
        if not len(selected):
            continue
        limit = radius(mesh, primary, selected)
        if limit <= 0:
            continue
        rows, indices, factors = distinct(source, primary, selected, limit)
        if len(rows):
            points = primary["references"][rows]
            yield dict(point_ids=primary["point_ids"][rows], targets=primary["targets"][rows],
                       bindings=bind(request, source, indices, points), weights=factors,
                       references=points)
