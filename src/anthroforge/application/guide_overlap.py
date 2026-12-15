"""Classify tissue volume intersections separately from enclosure and surface contact."""

from dataclasses import dataclass
from typing import Any

import manifold3d
import numpy as np


@dataclass
class Volume:
    tissue: Any
    lower: bool
    bounds: Any
    solid: Any = None

    def geometry(self) -> Any:
        if self.solid is None:
            self.solid = solid(self.tissue)
        return self.solid


def closed_geometry(row: Any) -> tuple[Any, Any]:
    xyz, faces = row.mesh.array(0), row.mesh.array(3)
    edges = np.column_stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel()))
    _, first, count = np.unique(np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True)
    rim = edges[first[count == 1]]
    if not len(rim):
        return xyz, faces
    a, b = rim.T
    offset = len(xyz)
    walls = np.vstack((np.column_stack((b, a, a + offset)), np.column_stack((b, a + offset, b + offset))))
    return np.vstack((xyz, row.base)), np.vstack((faces, faces[:, ::-1] + offset, walls))


def solid(row: Any) -> Any:
    return closed_solid(*closed_geometry(row), row.key)


def closed_solid(xyz, faces, key):
    xyz, indices = np.unique(xyz, axis=0, return_inverse=True)
    faces = indices[faces]
    faces = faces[np.all(faces != np.roll(faces, 1, axis=1), axis=1)]
    a, b, c = (xyz[faces[:, i]] - xyz[0] for i in range(3))
    if np.einsum("ij,ij->", a, np.cross(b, c)) < 0:
        faces = faces[:, ::-1]
    mesh = manifold3d.Mesh64(xyz.copy(), np.ascontiguousarray(faces, dtype=np.uint64))
    result = manifold3d.Manifold(mesh)
    if result.status() != manifold3d.Error.NoError:
        raise ValueError(f"Cannot establish a closed tissue volume for {key}: {result.status().name}.")
    return result


def candidates(current: Any, lower: Any, tolerance: float) -> Any:
    rows = [Volume(r, flag, np.array(r.mesh.bounds)) for flag, group in ((False, current), (True, lower)) for r in group]
    open_rows: list[Volume] = []
    for row in sorted(rows, key=lambda item: item.bounds[0]):
        open_rows = [other for other in open_rows if other.bounds[3] > row.bounds[0] + tolerance]
        for other in open_rows:
            if row.lower and other.lower:
                continue
            depth = np.minimum(row.bounds[3:], other.bounds[3:]) - np.maximum(row.bounds[:3], other.bounds[:3])
            if np.all(depth > tolerance):
                yield row, other
        open_rows.append(row)


def overlap(a: Volume, b: Volume, tolerance: float) -> float:
    return intersection_volume(a.geometry(), b.geometry(), tolerance, a.tissue.key, b.tissue.key)


def intersection_volume(left, right, tolerance, a, b):
    intersection = left ^ right
    if intersection.status() != manifold3d.Error.NoError:
        raise ValueError(f"Volume intersection failed for {a} and {b}.")
    volume = intersection.volume()
    return volume if volume > tolerance * intersection.surface_area() / 2 else 0.


def assess(doc: Any, rows: Any, lower: Any, scale: float) -> Any:
    warnings = []
    tolerance = max(scale * 1.e-8, np.finfo(float).eps)
    for a, b in candidates(rows, lower, tolerance):
        volume = overlap(a, b, tolerance)
        if volume <= 0:
            continue
        names = (doc.object(a.tissue.owner).name, doc.object(b.tissue.owner).name)
        if a.lower or b.lower:
            raise ValueError(f"Guide blocked by tissue penetration between {names[0]} and {names[1]}.")
        warnings.append(dict(tissues=[a.tissue.key, b.tissue.key], names=names, volume=volume))
    return warnings
