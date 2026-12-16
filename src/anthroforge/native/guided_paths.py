"""Continuous geodesics on an owned mesh, with a supporting face for each path span."""

import ctypes as c
from typing import Any

import numpy as np

from . import paths
from .construction import curve_records
from .mesh import D, GeometryEngine, Mesh, U, doubles, pointer


def configure(engine: GeometryEngine) -> None:
    from . import guide_displacement, guide_recovery, guided_charts

    guided_charts.configure(engine)
    guide_recovery.configure(engine)
    guide_displacement.configure(engine)
    integers = c.POINTER(c.c_int)
    engine.bind("af_guided_patch", [U, D, integers, integers, c.c_int, c.c_int, D, U], U)
    engine.bind("af_guided_path_previous", [U, D, D, c.c_int, c.c_int, U, U], U)
    engine.bind("af_guided_faces", [U, c.POINTER(c.c_int), c.c_int], c.c_int)


def evaluate(mesh: Mesh, frame: Any, curve: Any, cancel: int = 0, previous: Any = None) -> tuple[paths.Path, Any]:
    return trace(mesh, frame, curve_records(curve), curve.path_closed, cancel, previous)


def trace(mesh, frame, records, closed, cancel=0, previous=None):
    engine = mesh.engine
    transform = doubles(frame)
    if transform.size != 16:
        raise ValueError("A guided path needs a 4 by 4 placement matrix.")
    handle = engine.library.af_guided_path_previous(
        mesh.handle, pointer(transform), pointer(records), len(records), closed, previous.handle if previous else 0, cancel
    )
    path = paths.Path(engine, handle)
    count = engine.library.af_guided_faces(handle, None, 0)
    engine.check(count < 0)
    faces = np.empty(count, dtype=np.int32)
    value = engine.library.af_guided_faces(handle, faces.ctypes.data_as(c.POINTER(c.c_int)), count)
    engine.check(value != count)
    return path, np.frombuffer(faces.tobytes(), dtype=np.int32)
