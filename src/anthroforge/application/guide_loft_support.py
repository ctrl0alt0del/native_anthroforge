"""Verify disputed material stations on a connected section of an open guide loft."""

import numpy as np
from scipy.spatial import cKDTree

from . import curve_sources, guide_correspondence
from .guide_projection import face_normals, project
from .muscle_paint import walk

EPSILON = 1e-7


def supported_spans(mesh, source, base, samples, corners, cancel):
    if source.kind != "LOFT" or source.close_across or source.mirrored_rows or source.branches:
        return False
    if not source.across or len(source.across) + 1 != len(source.curves):
        return False
    edges = np.r_[0, np.cumsum(np.asarray(source.across) + 1)]
    if len(base) % (edges[-1] + 1):
        return False
    grid = base.reshape(edges[-1] + 1, -1, 3)
    spans = stations(grid, edges, samples)
    if spans is None:
        return False
    faces = walk.atlas(mesh).faces(corners)
    return all(verified(mesh, grid[[i, j], k], faces[group], cancel)
               for (i, j, k), group in spans.items())


def stations(grid, edges, samples):
    distance, ids = cKDTree(grid.reshape(-1, 3)).query(samples, k=2)
    if np.any(distance[:, 0] > EPSILON) or np.any(distance[:, 1] <= EPSILON):
        return None
    spans = {}
    for index, (row, col) in enumerate(zip(*np.divmod(ids[:, 0], grid.shape[1]), strict=True)):
        if row in edges:
            return None
        j = np.searchsorted(edges, row)
        a, b = edges[j - 1], edges[j]
        expected = grid[a, col] + (grid[b, col] - grid[a, col]) * ((row - a) / (b - a))
        if np.linalg.norm(expected - samples[index]) > EPSILON:
            return None
        spans.setdefault((a, b, col), []).append(index)
    return spans


def verified(mesh, anchors, faces, cancel):
    projected, normals, corners = project(mesh, anchors, cancel)
    if np.any(np.linalg.norm(projected - anchors, axis=1) > EPSILON):
        return False
    a, chord = projected[0], projected[1] - projected[0]
    axis = np.cross(chord, normals.sum(axis=0))
    if np.linalg.norm(axis) <= 1e-12:
        return False
    limit = np.array([2 * np.linalg.norm(chord)])
    path = walk.trace(mesh, a[None], corners[:1], axis[None], limit, cancel)
    crossed = section(path, a, chord)
    if not len(crossed) or not np.isin(faces, crossed).all():
        return False
    target = walk.atlas(mesh).faces(corners[1:])[0]
    return crossed[-1] == target and aligned(mesh, crossed, path.points, a, chord, normals)


def section(path, a, chord):
    t = (path.points - a) @ chord / (chord @ chord)
    hits = np.flatnonzero(t >= 1 - 1e-10)
    if not len(hits):
        return ()
    end = hits[0]
    if np.any(np.diff(t[:end + 1]) <= 0):
        return ()
    point = np.array([np.interp(1., t[:end + 1], col) for col in path.points[:end + 1].T])
    offset = path.points[:end] - a - np.outer(t[:end], chord)
    # The ordinary half-distance limit at the midpoint of a rail span is one quarter.
    peak = np.linalg.norm(offset, axis=1).max()
    if np.linalg.norm(point - a - chord) > EPSILON or peak > np.linalg.norm(chord) / 4 + EPSILON:
        return ()
    return path.faces[1:end + 1]


def aligned(mesh, crossed, points, a, chord, normals):
    # Compare every face with both interpolated normals at its section boundaries.
    xyz = mesh.array(0)[mesh.array(3)[crossed]]
    actual = face_normals(xyz)
    t = np.clip((points[:len(crossed) + 1] - a) @ chord / (chord @ chord), 0., 1.)
    expected = normals[0] + np.outer(t, normals[1] - normals[0])
    scale = np.linalg.norm(expected, axis=1)
    if np.any(scale <= 1e-12):
        return False
    expected /= scale[:, None]
    return all(np.all(walk.dots(actual, edge) >= .5) for edge in (expected[:-1], expected[1:]))


def witness(doc, resources, guide, use):
    path = resources.paths[doc.object(use.curve).result.asset]
    if path.capture is None or path.material is None:
        raise ValueError("Recapture the Membrane Fibers before building the next layer.")
    frame = np.asarray(curve_sources.use_frame(guide.engine, doc, use)).reshape(4, 4)
    actual = path.path.array()[:, :3] @ frame[:3, :3].T + frame[:3, 3]
    material = path.material @ frame[:3, :3].T + frame[:3, 3]
    triangles = guide.array(0)[path.capture.records[:, :3].astype(int)]
    return np.column_stack((actual, material, face_normals(triangles)))


def projected_support(guide, samples, rails, cancel):
    distance, nearest = cKDTree(rails[:, :3]).query(samples)
    trace = rails[nearest]
    # Remove local clearance before finding support, preserving the physical Tissue.
    reference = samples + trace[:, 3:6] - trace[:, :3]
    points, normals, corners = project(guide, reference, cancel)
    alignment = np.einsum("ij,ij->i", normals, trace[:, 6:])
    gap = np.linalg.norm(reference - points, axis=1)
    disputed = (alignment < 0.5) | (gap > 0.5 * distance + 1e-7)
    return points, corners, disputed


def loft_material(doc, resources, source, guide, samples, cancel, base):
    rails = np.vstack([witness(doc, resources, guide, use) for use in source.curves])
    points, corners, disputed = projected_support(guide, samples, rails, cancel)
    if disputed.any() and not supported_spans(
        guide, source, base, samples[disputed], corners[disputed], cancel
    ):
        raise ValueError(f"{source.name}: ambiguous guide support. Refine the Membrane rails.")
    faces = np.unique(corners, axis=0)
    return points, np.array([guide_correspondence.face_id(guide, f) for f in faces])
