"""Batched open-segment queries on a mesh's existing triangle index."""

import ctypes as c
from typing import Any

import numpy as np

from . import topology
from .mesh import D, GeometryEngine, Mesh, U, doubles, pointer

INT = c.POINTER(c.c_int)


def configure(engine: GeometryEngine) -> None:
    engine.bind("af_mesh_segment_obstructions", [U, c.c_int, D, D, INT, INT, U])


def obstructed(mesh: Mesh, starts: Any, ends: Any, excluded: Any, cancel: int) -> Any:
    starts, ends = doubles(starts), doubles(ends)
    if starts.shape != ends.shape or starts.shape != (len(starts), 3):
        raise ValueError("Segment queries require paired xyz rows.")
    ids = None if excluded is None else np.ascontiguousarray(excluded, dtype=np.int32)
    if ids is not None and ids.shape != (len(starts),):
        raise ValueError("Supply one excluded vertex per segment.")
    surface = mesh if mesh.prepared else topology.finalize(mesh, None, cancel)
    output = np.empty(len(starts), dtype=np.int32)
    args = (surface.handle, len(starts), pointer(starts), pointer(ends))
    skip = None if ids is None else ids.ctypes.data_as(INT)
    mesh.engine.check(mesh.engine.library.af_mesh_segment_obstructions(
        *args, skip, output.ctypes.data_as(INT), cancel
    ))
    return output.astype(bool)
