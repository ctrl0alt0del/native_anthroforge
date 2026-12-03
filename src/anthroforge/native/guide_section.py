"""Exact distance to the continuous plane section on an indexed query mesh."""

import ctypes as c

import numpy as np

from .mesh import D, U, doubles, pointer


def coordinate(mesh, axis, shift, point, tolerance, cancel):
    engine = mesh.engine
    engine.bind("af_guide_section_coordinate", [U, c.c_int, c.c_double, D, c.c_double, D, U])
    position, result = doubles(point), np.empty(4)
    status = engine.library.af_guide_section_coordinate(
        mesh.handle, axis, shift, pointer(position), tolerance, pointer(result), cancel
    )
    engine.check(status)
    return result[:3], result[3]


def upper_bound(mesh, axis, shift, spacing, points, cancel):
    engine = mesh.engine
    engine.bind("af_guide_section_bounds", [U,c.c_int,c.c_double,c.c_double,D,c.c_int,D,U])
    xyz = doubles(points)
    values = np.empty(len(xyz))
    engine.check(engine.library.af_guide_section_bounds(
        mesh.handle,axis,shift,spacing,pointer(xyz),len(xyz),pointer(values),cancel))
    return values
