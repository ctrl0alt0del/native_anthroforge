"""Mean Curvature Skeleton extraction for graph SCPs: owned raw graphs from closed meshes."""

import ctypes as c
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

from .mesh import INT64, D, GeometryEngine, U, doubles, pointer


class Settings(c.Structure):
    _fields_ = [
        ("laplacian_weight", c.c_double),
        ("velocity_weight", c.c_double),
        ("medial_weight", c.c_double),
        ("fixed_weight", c.c_double),
        ("min_edge_fraction", c.c_double),
        ("max_angle_degrees", c.c_double),
        ("area_tolerance", c.c_double),
        ("max_iterations", c.c_int),
        ("cotangent_limit", c.c_double),
    ]


@dataclass(frozen=True)
class RawGraph:
    """Skeleton nodes and edges; each node owns the input vertices it absorbed."""

    nodes: NDArray[Any]
    edges: NDArray[Any]
    offsets: NDArray[Any]
    correspondence: NDArray[Any]
    iterations: int
    area_ratio: float
    version: int

    def absorbed(self, node: int) -> NDArray[Any]:
        return self.correspondence[self.offsets[node] : self.offsets[node + 1]]


def configure(engine: GeometryEngine) -> None:
    engine.bind("af_skeleton_version", [], c.c_uint32)
    engine.bind("af_skeleton_default_settings", [c.POINTER(Settings)], None)
    engine.bind("af_skeleton_extract", [D, c.c_int64, INT64, c.c_int64, c.POINTER(Settings), U], U)
    engine.bind("af_skeleton_sizes", [U, INT64])
    engine.bind("af_skeleton_copy", [U, D, INT64, INT64, INT64, D])
    engine.bind("af_skeleton_release", [U], None)


def default_settings(engine: GeometryEngine) -> Settings:
    settings = Settings()
    engine.library.af_skeleton_default_settings(c.byref(settings))
    return settings


def extract(
    engine: GeometryEngine,
    vertices: Any,
    triangles: Any,
    settings: Settings | None = None,
    cancel: int = 0,
) -> RawGraph:
    """Run the flow on a closed, outward-oriented triangle mesh; the input stays unchanged."""
    positions, faces = doubles(vertices).reshape(-1), _indices(triangles)
    options = c.byref(settings) if settings else None
    count, indices = positions.size // 3, faces.ctypes.data_as(INT64)
    handle = engine.library.af_skeleton_extract(
        pointer(positions), count, indices, faces.size // 3, options, cancel
    )
    engine.check(not handle)
    try:
        return _copy(engine, handle)
    finally:
        engine.library.af_skeleton_release(handle)


def _indices(triangles: Any) -> NDArray[Any]:
    faces = np.ascontiguousarray(triangles, dtype=np.int64).reshape(-1)
    if faces.size % 3:
        raise ValueError("Triangles need three vertex indices each.")
    return faces


def _copy(engine: GeometryEngine, handle: int) -> RawGraph:
    library, sizes = engine.library, np.zeros(4, dtype=np.int64)
    engine.check(library.af_skeleton_sizes(handle, sizes.ctypes.data_as(INT64)))
    nodes, edges = np.empty((sizes[0], 3)), np.empty((sizes[1], 2), dtype=np.int64)
    offsets, correspondence = np.empty(sizes[0] + 1, np.int64), np.empty(sizes[2], np.int64)
    statistics = np.empty(1)
    integers = (array.ctypes.data_as(INT64) for array in (edges, offsets, correspondence))
    engine.check(library.af_skeleton_copy(handle, pointer(nodes), *integers, pointer(statistics)))
    version = int(library.af_skeleton_version())
    return RawGraph(
        nodes, edges, offsets, correspondence, int(sizes[3]), float(statistics[0]), version
    )
