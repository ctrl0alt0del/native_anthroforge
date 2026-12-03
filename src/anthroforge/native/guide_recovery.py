"""Recover a material landmark on a compatible, unambiguous guide sheet."""

import ctypes as c
from typing import Any

import numpy as np

from .mesh import D, U, doubles, pointer

MASK = c.POINTER(c.c_ubyte)


def configure(engine: Any) -> None:
    engine.bind("af_guide_recover", [U, MASK, D, c.c_double, c.c_double, D, U], c.c_int)


def locate(mesh: Any, allowed: Any, point: Any, normal: Any, scale: float, cancel: int) -> Any:
    mask = np.ascontiguousarray(allowed, dtype=np.uint8)
    if mask.shape != (mesh.counts[3],):
        raise ValueError("Invalid guide contributor mask.")
    probe, weights = doubles((*point, *normal)), np.empty(3, dtype=np.float64)
    face = mesh.engine.library.af_guide_recover(
        mesh.handle, mask.ctypes.data_as(MASK), pointer(probe), 2 * scale,
        max(0.05 * scale, 1e-12), pointer(weights), cancel,
    )
    mesh.engine.check(face < 0)
    return face, weights
