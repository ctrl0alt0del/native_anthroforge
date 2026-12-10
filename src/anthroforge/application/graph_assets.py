"""Graph SCP sources (specification_051 §2, §3): an .afgraph document baked into the mesh asset a
GRAPH SCP evaluates, as an imported mesh is.

The bake restores the stored built graph, binds the document's simplified rest surface (or one
built with default settings when the Shape stage was never visited) and deforms it by the stored
control values, so the asset holds the surface the editor shows. The document's bytes stay in
the asset as its source. Mesh files enter through the editor's mesh preparation instead.
"""

from hashlib import sha256
from pathlib import Path
from typing import Any

import numpy as np

from anthroforge.native import bone_graph
from anthroforge.native.mesh import GeometryEngine, Mesh

from . import graph_scp as scp
from . import graph_scp_file as codec
from . import graph_shape
from .assets import Asset
from .graph_editor_graph import default_shape

EXTENSION = ".afgraph"


def is_graph(path: Path) -> bool:
    return path.suffix.lower() == EXTENSION


def require_graph(path: Path) -> None:
    if not is_graph(path):
        raise ValueError(
            "Only graph SCP files (.afgraph) become SCPs; prepare a mesh with New SCP from mesh."
        )


def source_asset(engine: GeometryEngine, path: Path, cancel: Any) -> Asset:
    """A graph SCP file, baked."""
    require_graph(path)
    return graph_asset(engine, path.read_bytes(), path.name, cancel)


def graph_asset(engine: GeometryEngine, data: bytes, source: str, cancel: Any) -> Asset:
    document = codec.decode(data)
    if cancel.is_set():
        raise ValueError("Import cancelled.")
    settings = document.inputs.settings
    mesh = baked(engine, document)
    return Asset(mesh, source, sha256(data).hexdigest(), settings.units, settings.y_up, data)


def baked(engine: GeometryEngine, document: scp.GraphScp) -> Mesh:
    """The deformed simplified surface, in the source file's own coordinates."""
    vertices, triangles = surface(engine, document)
    corners = np.asarray(triangles, np.int64).reshape(-1)
    return engine.create_mesh(vertices, corners, np.arange(0, len(corners) + 1, 3))


def surface(engine: GeometryEngine, document: scp.GraphScp) -> tuple[Any, Any]:
    graph, working = document.graph, document.preparation.working
    if graph is None or working is None:
        raise ValueError("This graph SCP has no graph yet; extract one in the editor first.")
    built = bone_graph.restore(
        engine, graph.built, (working.vertices, working.triangles), graph.twins
    )
    shape = document.shape or default_shape(engine, document, len(built.arrays["control_kind"]))
    return graph_shape.bind(built, shape.rest).deform(shape.controls), shape.rest.triangles


def bone_name(document: scp.GraphScp, fallback: str) -> str:
    """The object or piece the editor recorded, else the fallback (a file name's stem)."""
    return document.inputs.source.name or fallback


def recorded_name(path: Path) -> str:
    """bone_name of a graph SCP file, reading only its manifest."""
    return codec.read_source_name(path) or path.stem
