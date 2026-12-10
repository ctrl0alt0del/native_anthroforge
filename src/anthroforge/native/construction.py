"""Batched construction/deformation adapters. Geometry computation remains native."""

import ctypes as c
from typing import Any

import numpy as np

from anthroforge.core.construction import Curve
from anthroforge.core.entities import IDENTITY
from anthroforge.core.solidify import SolidifySettings

from .mesh import D, GeometryEngine, Mesh, U, doubles, pointer

INT = c.c_int
F = c.c_double
HANDLES = ("AUTO", "ALIGNED", "FREE", "VECTOR")


def configure(engine: GeometryEngine) -> None:
    engine.bind("af_curve_handles", [D, INT, INT])
    engine.bind("af_mesh_deformed", [U, D, c.c_int64, U], U)
    engine.bind("af_matrix_relative", [D, D, D])
    engine.bind("af_matrix_product", [D, D, D])
    configure_deformers(engine)


def configure_deformers(engine: GeometryEngine) -> None:
    """The standalone hook kernel and the sheet thickening skeletal volumes use."""
    engine.bind("af_hook", [D, INT, D, D, D, F, F, INT, D, D, INT, U])
    engine.bind("af_solidify", [U, D, D, U], U)


def matrix(engine: GeometryEngine, a: Any, b: Any, relative: bool = False) -> tuple[float, ...]:
    left, right, output = doubles(a), doubles(b), np.empty(16)
    operation = engine.library.af_matrix_relative if relative else engine.library.af_matrix_product
    engine.check(operation(pointer(left), pointer(right), pointer(output)))
    return tuple(output.tolist())


def curve_records(curve: Curve) -> Any:
    return doubles(
        [
            (
                *p.position,
                *p.left,
                *p.right,
                p.radius,
                p.tilt,
                HANDLES.index(p.left_mode),
                HANDLES.index(p.right_mode),
            )
            for p in curve.points
        ]
    )


def resolved_curve(engine: GeometryEngine, curve: Curve, records: Any = None) -> Any:
    records = curve_records(curve) if records is None else doubles(records)
    records[:, 11:13] %= 4
    if curve.engine == "POLYLINE":
        records[:, 11:13] = 3
    engine.check(
        engine.library.af_curve_handles(pointer(records), len(curve.points), curve.path_closed)
    )
    return records


def owned_mesh(engine: GeometryEngine, handle: int) -> Mesh:
    engine.check(not handle)
    return Mesh(engine, handle)


def deformed(source: Mesh, points: Any, cancel: int = 0) -> Mesh:
    data = doubles(points)
    if data.shape != source.array(0).shape:
        raise ValueError("Deformation must preserve vertex count.")
    return owned_mesh(
        source.engine,
        source.engine.library.af_mesh_deformed(
            source.handle,
            pointer(data),
            len(data),
            cancel,
        ),
    )


def weighted_hook(
    engine: GeometryEngine, points: Any, transform: Any, weights: Any, strength: float, cancel: int
) -> Any:
    """Move each point by strength x weight x (transform . p - p), with no radius falloff."""
    data, weights = doubles(points).copy(), doubles(weights)
    if len(weights) != len(data):
        raise ValueError("Every hooked element needs one weight.")
    matrix, center, custom = doubles(transform), doubles((0.0, 0.0, 0.0)), doubles((0, 0, 1, 1))
    args = (pointer(data), len(data), pointer(matrix), pointer(doubles(IDENTITY)), pointer(center))
    options = (strength, 0.0, 0, pointer(weights), pointer(custom), 2)
    engine.check(engine.library.af_hook(*args, *options, cancel))
    return data


THICKNESS_FIELDS = (
    "thickness",
    "offset",
    "rim",
    "rim_only",
    "even",
    "high_quality_normals",
    "flip",
    "clamp",
    "angle_clamp",
    "invert",
    "minimum",
)


def thickness_arguments(settings: SolidifySettings) -> Any:
    return doubles([getattr(settings, name) for name in THICKNESS_FIELDS])


def solidify(source: Mesh, settings: SolidifySettings, cancel: int) -> Mesh:
    values = thickness_arguments(settings)
    weights = doubles(settings.weights) if settings.weights else None
    if weights is not None and len(weights) != source.counts[0]:
        raise ValueError("Thickness weights do not match the unthickened mesh.")
    return owned_mesh(
        source.engine,
        source.engine.library.af_solidify(
            source.handle,
            pointer(values),
            pointer(weights) if weights is not None else None,
            cancel,
        ),
    )
