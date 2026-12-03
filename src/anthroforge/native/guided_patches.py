"""Build an interior from native shortest-path traces in document coordinates."""

import ctypes as c
from typing import Any

import numpy as np

from .mesh import Mesh, doubles, pointer


def clip(guide: Mesh, loops: Any, face: int, position: Any, cancel: int = 0) -> Mesh:
    groups = list(loops)
    if not groups or any(len(points) != len(faces) or len(faces) < 3 for points, faces in groups):
        raise ValueError("Each guided patch boundary needs a complete closed trace.")
    offsets = np.cumsum([0, *(len(faces) for _, faces in groups)], dtype=np.int32)
    points = doubles(np.concatenate([points for points, _ in groups]))
    faces = np.ascontiguousarray(np.concatenate([faces for _, faces in groups]), dtype=np.int32)
    ints = c.POINTER(c.c_int)
    handle = guide.engine.library.af_guided_patch(
        guide.handle, pointer(points), faces.ctypes.data_as(ints), offsets.ctypes.data_as(ints),
        len(groups), face, pointer(doubles(position)), cancel,
    )
    guide.engine.check(not handle)
    return Mesh(guide.engine, handle)
