"""Limit perimeter and clearance edits to the currently painted surface."""

from dataclasses import replace

import numpy as np

from .geometry import length, project, rows
from .strips import perimeter


def on_ribbon(mesh, draft, strokes, cancel):
    if not draft.strokes:
        raise ValueError("Paint the main direction first.")
    if not draft.ribbon or not draft.ribbon.parts:
        return ()
    result = []
    for stroke in strokes:
        parts = [part for part in draft.ribbon.parts if part.sheet == stroke.sheet]
        if stroke.mode == "clearance":
            edit = clearance(mesh, parts, stroke, cancel)
        else:
            edit = boundary(parts, stroke)
        if edit:
            result.append(edit)
    return tuple(result)


def boundary(parts, stroke):
    stations = []
    for part in parts:
        hit, _, _ = perimeter(part, stroke)
        stations.extend(rows(part.xyz[hit]))
    if stations:
        return replace(stroke, stations=tuple(stations))


def local_region(mesh, patch, stroke):
    # Retain only clipped triangles within the stroke bounds, owned by this session edit.
    points = np.asarray(stroke.points)
    lower = points.min(0) - stroke.width / 2
    upper = points.max(0) + stroke.width / 2
    triangles = patch.points[patch.triangles]
    keep = ((triangles.max(1) >= lower) & (triangles.min(1) <= upper)).all(1)
    if not keep.any():
        return None
    vertices, indices = np.unique(patch.triangles[keep].ravel(), return_inverse=True)
    starts = np.arange(0, len(indices) + 1, 3)
    return mesh.engine.create_mesh(patch.points[vertices], indices, starts)


def touches(surface, stroke, cancel):
    points = np.asarray(stroke.points)
    nearest, normals, _ = project(surface, points, cancel)
    distance = length(points - nearest)
    same = (normals * stroke.normals).sum(-1) > .5
    radius = np.min(stroke.widths, axis=-1)
    return same & (distance <= radius) & (distance < stroke.width / 2)


def clearance(mesh, parts, stroke, cancel):
    keep = np.zeros(len(stroke.points), dtype=bool)
    regions = []
    for part in parts:
        surface = local_region(mesh, part.patch, stroke)
        if surface is None:
            continue
        hit = touches(surface, stroke, cancel)
        if hit.any():
            regions.append(surface)
            keep |= hit
    if keep.any():
        return replace(stroke, regions=tuple(regions), points=rows(np.asarray(stroke.points)[keep]),
                       normals=rows(np.asarray(stroke.normals)[keep]),
                       widths=rows(np.asarray(stroke.widths)[keep]))


def contains(regions, points, cancel):
    inside = np.zeros(len(points), dtype=bool)
    for region in regions:
        nearest, _, _ = project(region, points, cancel)
        inside |= length(nearest - points) < 1e-8
    return inside
