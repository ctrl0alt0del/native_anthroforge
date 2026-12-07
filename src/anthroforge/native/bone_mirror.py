"""Mirror plane of a bone mesh (specification §4.2): the automatic fit and the mirror residual;
and mirror half (§4.3), the source side joined to its reflection."""

import ctypes as c
from dataclasses import dataclass

from .bone_mesh import Report, _Report, _report, _result
from .mesh import GeometryEngine, Mesh, U

Vector = tuple[float, float, float]


class _Residual(c.Structure):
    _fields_ = [(name, c.c_double) for name in ("rms", "positive", "negative")]


@dataclass(frozen=True)
class Plane:
    point: Vector
    normal: Vector  # Unit length.


@dataclass(frozen=True)
class Residual:
    """Area-weighted RMS distance from reflected vertices to the surface, in mesh units, overall
    and for the vertices on the positive side (along the normal) and the negative side."""

    rms: float
    positive: float
    negative: float

    @property
    def better_side(self) -> int:
        """+1 or -1: the side with the lower residual, the default source side."""
        return 1 if self.positive <= self.negative else -1


def configure(engine: GeometryEngine) -> None:
    plane, residual = c.POINTER(c.c_double), c.POINTER(_Residual)
    engine.bind("af_bone_mirror_fit", [U, plane, residual])
    engine.bind("af_bone_mirror_residual", [U, plane, residual])
    engine.bind("af_bone_mirror_half", [U, plane, c.c_int, c.POINTER(_Report), U], U)


def fit(mesh: Mesh) -> tuple[Plane, Residual]:
    """The plane with the lowest residual from the three principal planes, each refined."""
    values, native = (c.c_double * 6)(), _Residual()
    mesh.engine.check(mesh.engine.library.af_bone_mirror_fit(mesh.handle, values, c.byref(native)))
    return _plane(values), _residual(native)


def residual(mesh: Mesh, plane: Plane) -> Residual:
    values, native = (c.c_double * 6)(*plane.point, *plane.normal), _Residual()
    library = mesh.engine.library
    mesh.engine.check(library.af_bone_mirror_residual(mesh.handle, values, c.byref(native)))
    return _residual(native)


def half(mesh: Mesh, plane: Plane, side: int, cancel: int = 0) -> tuple[Mesh, Report]:
    """The source side (+1: along the normal) welded to its reflection, with the check of the
    result and the welded seam vertices and faces dropped on the plane."""
    values, native = (c.c_double * 6)(*plane.point, *plane.normal), _Report()
    library = mesh.engine.library
    handle = library.af_bone_mirror_half(mesh.handle, values, side, c.byref(native), cancel)
    return _result(mesh.engine, handle), _report(native)


def _plane(values: c.Array[c.c_double]) -> Plane:
    return Plane((values[0], values[1], values[2]), (values[3], values[4], values[5]))


def _residual(native: _Residual) -> Residual:
    return Residual(native.rms, native.positive, native.negative)
