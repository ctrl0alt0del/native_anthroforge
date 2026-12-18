"""Clean the supplied triangle soup without filling openings until explicitly requested."""

from dataclasses import replace
from pathlib import Path

import igl
import numpy as np

from anthroforge.native import bone_mesh

from .model import Source, Surface, frozen


def intake(engine, path, units, y_up, cancel=0):
    path = Path(path)
    if path.suffix.lower() not in (".obj", ".stl", ".ply") or not path.is_file():
        raise ValueError("Choose an existing OBJ, STL or PLY mesh.")
    if not np.isfinite(units) or units <= 0:
        raise ValueError("Choose positive file units.")
    mesh, skipped = read(engine, path, units, y_up, cancel)
    clean, report = bone_mesh.repair(mesh, bone_mesh.RepairSettings(weld=1e-12, hole=0))
    labels = bone_mesh.pieces(clean)
    removed = skipped + report.removed_degenerate + report.removed_duplicates
    counts = tuple(map(int, np.bincount(labels)))
    return Source(path.stem, Surface.read(clean), frozen(labels), counts, removed)


def read(engine, path, units, y_up, cancel):
    try:
        return engine.import_mesh(path, units, y_up, cancel), 0
    except ValueError as exc:
        if "degenerate polygon" not in str(exc).lower():
            raise
    vertices, faces = igl.read_triangle_mesh(str(path))
    if y_up:
        vertices = vertices[:, [0, 2, 1]] * [1, -1, 1]
    return filtered(engine, vertices * units, faces)


def filtered(engine, vertices, faces):
    valid = faces.size and faces.min() >= 0 and faces.max() < len(vertices)
    if not np.isfinite(vertices).all() or not valid:
        raise ValueError("Invalid triangle soup.")
    a, b, c = vertices[faces].transpose(1, 0, 2)
    keep = np.any(np.cross(b - a, c - a) != 0, axis=1)
    if not keep.any():
        raise ValueError("The file contains no usable triangles.")
    return triangles(engine, vertices, faces[keep]), int((~keep).sum())


def triangles(engine, vertices, faces):
    return engine.create_mesh(vertices, faces.ravel(), np.arange(0, faces.size + 1, 3))


def selected(engine, source, index):
    if index < 0 or index >= len(source.counts):
        raise ValueError("Choose an available mesh part.")
    ids, inv = np.unique(source.full.f[source.labels == index], return_inverse=True)
    return triangles(engine, source.full.v[ids], inv.reshape(-1, 3))


def component(engine, source, index, repair):
    mesh = selected(engine, source, index)
    report = bone_mesh.check(mesh)
    if not report.closed_manifold and repair:
        mesh, report = bone_mesh.repair(mesh)
    if not report.closed_manifold:
        detail = "Repair failed." if repair else "Allow repair to separate seams or fill holes."
        raise ValueError(f"Part {index + 1} needs a closed manifold. {detail}")
    if mesh.counts[0] < 8:
        raise ValueError(f"Part {index + 1} is too small for graph fitting.")
    return mesh, report.holes_filled


def separate(engine, source, parts):
    """Split nonmanifold seams by duplicating indices. Never discard a newly isolated island."""
    for index in parts:
        mesh = selected(engine, source, index)
        report = bone_mesh.check(mesh)
        if report.nonmanifold_edges or report.nonmanifold_vertices:
            source = split_seams(engine, source, index)
    return source


def split_seams(engine, source, index):
    mask = source.labels == index
    surface = source.full
    split, ids = igl.split_nonmanifold(surface.f[mask])
    mesh = triangles(engine, surface.v[ids], split)
    pieces = bone_mesh.pieces(mesh)
    labels = source.labels.copy()
    labels[mask] = np.where(pieces, pieces + len(source.counts) - 1, index)
    faces = surface.f.copy()
    faces[mask] = split + len(surface.v)
    vertices = np.vstack((surface.v, surface.v[ids]))
    full = Surface(frozen(vertices), frozen(faces))
    counts = tuple(map(int, np.bincount(labels)))
    return replace(source, full=full, labels=frozen(labels), counts=counts)
