"""Derived data of graph SCPs (architecture_052 A3): the decoded asset, prepared and built graphs,
rest surfaces and bindings, kept at run time only and rebuilt on demand after open.

Native entries are also keyed by the engine that made them; each holds its engine, so the
identity is not reused while the entry lives.

Each entry is keyed by the asset's digest and the construction fields it depends on, so an edit
recomputes only what it changes: a control value reuses the binding, a detail change reuses the
rest surface. Workers can create unrelated immutable entries concurrently. A racing miss
reuses the first published entry.
"""

from collections import OrderedDict
from collections.abc import Callable
from dataclasses import replace
from threading import RLock
from typing import Any, TypeVar

import numpy as np

from anthroforge.core.graph_construction import GraphConstruction
from anthroforge.native.bone_graph import BuiltGraph, PreparedGraph
from anthroforge.native.bone_skin import Binding
from anthroforge.native.mesh import GeometryEngine, Mesh

from . import graph_control_keys as control_keys
from . import graph_frames, graph_shape
from . import graph_scp as scp
from . import graph_scp_file as codec
from .assets import Asset
from .graph_archive import SourceReader
from .graph_constructions import native_rules, surface_settings
from .graph_editor import prepared_graph, working_mesh

LIMIT = 32  # Entries kept; a few bones under edit each hold four or five.
T = TypeVar("T")


class GraphSkinCache:
    def __init__(self, limit: int = LIMIT) -> None:
        self._lock, self._items, self.limit = RLock(), OrderedDict[Any, Any](), limit

    def get(self, key: Any, make: Callable[[], T]) -> T:
        with self._lock:
            if key in self._items:
                self._items.move_to_end(key)
                return self._items[key]  # type: ignore[no-any-return]
        value = make()
        with self._lock:
            value = self._items.setdefault(key, value)
            self._items.move_to_end(key)
            while len(self._items) > self.limit:
                self._items.popitem(last=False)
            return value


CACHE = GraphSkinCache()
SOURCES = SourceReader()


def source(asset: Asset) -> scp.GraphScp:
    if not asset.graph:
        raise ValueError("A graph SCP needs its graph asset.")
    return CACHE.get(("source", asset.digest), lambda: codec.decode(asset.graph, SOURCES))


def prepared(engine: GeometryEngine, asset: Asset, mirrored: bool) -> PreparedGraph:
    def make() -> PreparedGraph:
        document = source(asset)
        if document.graph is None:
            raise ValueError("This graph SCP has no graph yet; extract one in the editor first.")
        graph = replace(document.graph, mirrored=mirrored)
        return prepared_graph(engine, replace(document, graph=graph))

    return CACHE.get(("prepared", id(engine), asset.digest, mirrored), make)


def built(engine: GeometryEngine, asset: Asset, value: GraphConstruction) -> BuiltGraph:
    key = ("built", id(engine), asset.digest, value.threshold, value.rules, value.mirrored)
    graph = prepared(engine, asset, value.mirrored)
    return CACHE.get(key, lambda: graph.build(value.threshold, native_rules(value.rules)))


def rest(
    engine: GeometryEngine, asset: Asset, value: GraphConstruction, cancel: int = 0
) -> graph_shape.RestSurface:
    """The asset's own rest surface when its settings match, else one made from the working mesh."""
    settings, document = surface_settings(value), source(asset)
    if document.shape is not None and document.shape.surface == settings:
        return document.shape.rest
    working = document.preparation.working
    if working is None:
        raise ValueError("The shape needs a prepared working mesh.")
    make = lambda: graph_shape.rest_surface(working_mesh(engine, working), settings, cancel)  # noqa: E731
    return CACHE.get(("rest", asset.digest, settings), make)


def binding(
    engine: GeometryEngine, asset: Asset, value: GraphConstruction, cancel: int = 0
) -> Binding:
    key = (
        "binding",
        id(engine),
        asset.digest,
        value.threshold,
        value.rules,
        value.mirrored,
        surface_settings(value),
    )
    graph, surface = built(engine, asset, value), rest(engine, asset, value, cancel)
    return CACHE.get(key, lambda: graph_shape.bind(graph, surface))


def mesh(engine: GeometryEngine, asset: Asset, value: GraphConstruction, cancel: int = 0) -> Mesh:
    """The rest surface deformed by the construction's control values, in the asset's frame."""
    skin, surface = binding(engine, asset, value, cancel), rest(engine, asset, value, cancel)
    identities = control_keys.keys(built(engine, asset, value).arrays)
    vertices = skin.deform(control_keys.dense(identities, value.controls))
    corners = np.asarray(surface.triangles, np.int64).reshape(-1)
    return engine.create_mesh(vertices, corners, np.arange(0, len(corners) + 1, 3))


def frames(
    engine: GeometryEngine, asset: Asset, value: GraphConstruction
) -> graph_frames.GraphFrames:
    """Rest and deformed control frames for the construction's values, in the asset's frame."""
    graph = built(engine, asset, value)
    rows = control_keys.dense(control_keys.keys(graph.arrays), value.controls)
    return graph_frames.control_frames(graph, rows)
