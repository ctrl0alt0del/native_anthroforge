"""Shape stage (specification §6.2): the rest surface the graph deforms and its binding.

The rest surface is the working mesh smoothed and reduced once; each of its vertices is skinned
through the working-mesh vertex nearest it, so a shape update deforms only the reduced surface.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.native import bone_mesh
from anthroforge.native.bone_graph import BuiltGraph
from anthroforge.native.bone_skin import Binding
from anthroforge.native.mesh import Mesh

BLEND = 0.035  # Skinning σ, fraction of the bounding-box diagonal (prototype default).


@dataclass(frozen=True)
class SurfaceSettings:
    faces: int = bone_mesh.SURFACE_FACES
    smooth: int = bone_mesh.SURFACE_SMOOTH


@dataclass(frozen=True)
class RestSurface:
    """Rest-pose surface: vertices, triangles and each vertex's source working-mesh vertex."""

    vertices: NDArray[Any]
    triangles: NDArray[Any]
    sources: NDArray[Any]


def rest_surface(working: Mesh, settings: SurfaceSettings, cancel: int = 0) -> RestSurface:
    surface, _ = bone_mesh.surface(working, settings.faces, settings.smooth, cancel)
    vertices = np.array(surface.array(0))
    triangles = np.array(surface.array(3), np.int64)
    return RestSurface(vertices, triangles, bone_mesh.nearest_vertices(working, vertices))


def bind(graph: BuiltGraph, surface: RestSurface, blend: float = BLEND) -> Binding:
    """Bind the rest surface to a built graph; Binding.deform gives the shaped vertices."""
    return Binding(graph, surface.vertices, surface.sources, blend)
