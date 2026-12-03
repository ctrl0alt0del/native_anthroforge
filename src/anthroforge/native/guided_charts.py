"""Fit material charts to a clipped footprint and transfer an evaluated tissue side."""

import ctypes as c

from .mesh import U, GeometryEngine, Mesh


def configure(engine: GeometryEngine) -> None:
    engine.bind("af_guided_chart_refine", [U, c.c_int, U], U)
    engine.bind("af_guided_chart_capture", [U, U, c.POINTER(U), U], U)
    engine.bind("af_guided_chart_transfer", [U, U, U, U], U)


def refine(patch: Mesh, resolution: int, cancel: int) -> Mesh:
    handle = patch.engine.library.af_guided_chart_refine(patch.handle, resolution, cancel)
    patch.engine.check(not handle)
    return Mesh(patch.engine, handle)


def capture(patch: Mesh, chart: Mesh, cancel: int) -> tuple[Mesh, Mesh]:
    fitted = U()
    handle = patch.engine.library.af_guided_chart_capture(patch.handle, chart.handle, c.byref(fitted), cancel)
    patch.engine.check(not handle)
    return Mesh(patch.engine, handle), Mesh(patch.engine, fitted.value)


def transfer(patch: Mesh, chart: Mesh, side: Mesh, cancel: int) -> Mesh:
    handle = patch.engine.library.af_guided_chart_transfer(patch.handle, chart.handle, side.handle, cancel)
    patch.engine.check(not handle)
    return Mesh(patch.engine, handle)
