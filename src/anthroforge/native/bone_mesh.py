"""Preparation of bone meshes for graph SCPs: weld, connected pieces, the closed-manifold check
MCS needs, assisted repair with a report, and quadric reduction to the working resolution."""

import ctypes as c
from dataclasses import dataclass, fields
from typing import Any

import numpy as np
from numpy.typing import NDArray

from .mesh import INT64, GeometryEngine, Mesh, U

WORKING_FACES = 9000  # Specification §4.1 default target.


_COUNTS = "pieces boundary_edges nonmanifold_edges nonmanifold_vertices orientation_conflicts"
_CHANGES = "welded removed_degenerate removed_duplicates removed_unreferenced flipped holes_filled"


class _Report(c.Structure):
    _fields_ = [
        *[(name, c.c_int64) for name in f"{_COUNTS} degenerate".split()],
        *[(name, c.c_double) for name in "volume area diagonal".split()],
        ("closed_manifold", c.c_int),
        *[(name, c.c_int64) for name in f"{_CHANGES} holes_left largest_hole".split()],
    ]


class _Repair(c.Structure):
    _fields_ = [("weld", c.c_double), ("hole", c.c_double)]


@dataclass(frozen=True)
class Report:
    """Check of a mesh and what the operation that produced it changed."""

    pieces: int
    boundary_edges: int
    nonmanifold_edges: int
    nonmanifold_vertices: int
    orientation_conflicts: int
    degenerate: int
    volume: float
    area: float
    diagonal: float
    closed_manifold: bool
    welded: int
    removed_degenerate: int
    removed_duplicates: int
    removed_unreferenced: int
    flipped: int
    holes_filled: int
    holes_left: int
    largest_hole: int


@dataclass(frozen=True)
class RepairSettings:
    weld: float = 1e-6  # Weld distance, fraction of the bounding-box diagonal.
    hole: float = 0.25  # Largest filled hole perimeter, fraction of the diagonal.


DEFAULT_REPAIR = RepairSettings()


def configure(engine: GeometryEngine) -> None:
    report = c.POINTER(_Report)
    engine.bind("af_bone_mesh_check", [U, report])
    engine.bind("af_bone_mesh_weld", [U, c.c_double, report], U)
    engine.bind("af_bone_mesh_pieces", [U, INT64], c.c_int64)
    engine.bind("af_bone_mesh_piece", [U, c.c_int64], U)
    engine.bind("af_bone_mesh_faces", [U, INT64, c.c_int64, c.c_int64], U)
    engine.bind("af_bone_mesh_repair", [U, c.POINTER(_Repair), report], U)
    engine.bind("af_bone_mesh_reduce", [U, c.c_int64, report, U], U)


def check(mesh: Mesh) -> Report:
    native = _Report()
    mesh.engine.check(mesh.engine.library.af_bone_mesh_check(mesh.handle, c.byref(native)))
    return _report(native)


def weld(mesh: Mesh, distance: float = RepairSettings.weld) -> tuple[Mesh, Report]:
    native = _Report()
    handle = mesh.engine.library.af_bone_mesh_weld(mesh.handle, distance, c.byref(native))
    return _result(mesh.engine, handle), _report(native)


def pieces(mesh: Mesh) -> NDArray[Any]:
    """Piece label per triangle, largest area first; pieces connect through shared vertices."""
    labels = np.zeros(mesh.counts[3], np.int64)
    count = mesh.engine.library.af_bone_mesh_pieces(mesh.handle, labels.ctypes.data_as(INT64))
    mesh.engine.check(count < 0)
    return labels


def piece(mesh: Mesh, index: int) -> Mesh:
    return _result(mesh.engine, mesh.engine.library.af_bone_mesh_piece(mesh.handle, index))


def faces(mesh: Mesh, labels: NDArray[Any], label: int) -> Mesh:
    """The faces labelled label, from one label per mesh face (polygon, before triangulation)."""
    values = np.ascontiguousarray(labels, np.int64)
    pointer = values.ctypes.data_as(INT64)
    handle = mesh.engine.library.af_bone_mesh_faces(mesh.handle, pointer, len(values), label)
    return _result(mesh.engine, handle)


def repair(mesh: Mesh, settings: RepairSettings = DEFAULT_REPAIR) -> tuple[Mesh, Report]:
    native, values = _Report(), _Repair(settings.weld, settings.hole)
    handle = mesh.engine.library.af_bone_mesh_repair(mesh.handle, c.byref(values), c.byref(native))
    return _result(mesh.engine, handle), _report(native)


def reduce(mesh: Mesh, target: int = WORKING_FACES, cancel: int = 0) -> tuple[Mesh, Report]:
    native = _Report()
    handle = mesh.engine.library.af_bone_mesh_reduce(mesh.handle, target, c.byref(native), cancel)
    return _result(mesh.engine, handle), _report(native)


def _result(engine: GeometryEngine, handle: int) -> Mesh:
    engine.check(not handle)
    return Mesh(engine, handle)


def _report(native: _Report) -> Report:
    values = {field.name: getattr(native, field.name) for field in fields(Report)}
    values["closed_manifold"] = bool(values["closed_manifold"])
    return Report(**values)
