"""Native material fields and simultaneous local clearance corrections."""

import ctypes as c
from typing import Any

import numpy as np

from anthroforge.core.guide_clearance import Lengths

from .mesh import D, GeometryEngine, Mesh, U, doubles, pointer

INT = c.POINTER(c.c_int)
BYTE = c.POINTER(c.c_ubyte)


class Stalled(ValueError):
    """Local correction cannot separate the current contact set."""


def configure(engine: GeometryEngine) -> None:
    scalar = c.c_double
    motion_args = [U, U, D, INT, c.c_int, scalar, scalar, D, BYTE, U]
    engine.bind("af_guide_material_motion_scaled", motion_args)
    engine.bind("af_guide_correct_scaled", [U, c.POINTER(U), c.c_int, BYTE, scalar, scalar, D, U])


def motion(
    guide: Mesh, tissue: Mesh, base: Any, faces: Any, lengths: Lengths, cancel: int
) -> tuple[Any, Any]:
    base, faces = doubles(base), np.ascontiguousarray(faces, dtype=np.int32)
    if base.shape != tissue.array(0).shape or faces.ndim != 1 or not len(faces):
        raise ValueError("Invalid tissue-to-guide material correspondence.")
    field = np.zeros_like(guide.array(0))
    mask = np.zeros(len(field), dtype=np.uint8)
    guide.engine.check(guide.engine.library.af_guide_material_motion_scaled(
        guide.handle, tissue.handle, pointer(base), faces.ctypes.data_as(INT), len(faces), *lengths,
        pointer(field), mask.ctypes.data_as(BYTE), cancel,
    ))
    indices = np.flatnonzero(mask)
    return indices, field[indices]


def correct(guide: Mesh, tissues: Any, mask: Any, lengths: Lengths, xyz: Any, cancel: int) -> None:
    handles = (U * len(tissues))(*(mesh.handle for mesh in tissues))
    active = np.ascontiguousarray(mask, dtype=np.uint8)
    if xyz.shape != guide.array(0).shape or len(active) != len(xyz):
        raise ValueError("Invalid guide clearance buffers.")
    status = guide.engine.library.af_guide_correct_scaled(
        guide.handle, handles, len(handles), active.ctypes.data_as(BYTE),
        *lengths, pointer(xyz), cancel,
    )
    try:
        guide.engine.check(status)
    except ValueError as exc:
        if str(exc) == "Local guide clearance stalled on an unresolved contact.":
            raise Stalled(str(exc)) from exc
        raise
