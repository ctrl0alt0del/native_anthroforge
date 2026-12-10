"""Translation between a graph SCP file and an SCP's graph construction (specification_052 §4.1).

"Add to document" splits the editor's document: the file stays the asset, and its Graph and Shape
stage work becomes the SCP's `GraphConstruction`. "Edit in graph editor" joins them again: the
asset's document with the construction's graph rebuilt and its control values laid out.
"""

from dataclasses import asdict, replace
from typing import Any

from anthroforge.core.graph_construction import GraphConstruction, GraphRules
from anthroforge.native import bone_graph

from . import graph_control_keys as control_keys
from . import graph_scp as scp
from . import graph_shape


def construction(document: scp.GraphScp) -> GraphConstruction:
    """The Graph and Shape stage work of a graph SCP file; it needs a graph."""
    graph, shape = document.graph, document.shape
    if graph is None:
        raise ValueError("This graph SCP has no graph yet; extract one in the editor first.")
    identities = control_keys.keys(graph.built)
    surface = surface_for_document(document)
    assert surface.faces is not None
    controls = () if shape is None else control_keys.sparse(identities, shape.controls)
    root = None if graph.fk_root is None else identities[graph.fk_root]
    sizes = (graph.threshold, surface.faces, surface.smooth, identities)
    pose = (controls, shape.rotation if shape is not None else scp.LOCAL, root)
    return GraphConstruction(
        *sizes, graph_rules(graph.rules), graph.mirrored, *pose, surface.keep_percent
    )


def surface_for_document(document: scp.GraphScp) -> graph_shape.SurfaceSettings:
    working = document.preparation.working
    if working is None:
        raise ValueError("The surface needs a prepared working mesh.")
    settings = document.shape.surface if document.shape else graph_shape.SurfaceSettings()
    return settings.resolved(len(working.vertices), len(working.triangles))


def graph_rules(rules: bone_graph.Rules) -> GraphRules:
    return GraphRules(**asdict(rules))


def native_rules(rules: GraphRules) -> bone_graph.Rules:
    values = {name: getattr(rules, name) for name in GraphRules.__slots__}  # type: ignore[attr-defined]
    return bone_graph.Rules(**values)


def surface_settings(value: GraphConstruction) -> graph_shape.SurfaceSettings:
    return graph_shape.SurfaceSettings(value.faces, value.smooth, value.keep_percent)


def graph_state(document: scp.GraphScp, value: GraphConstruction, built: Any) -> scp.GraphState:
    """The asset's graph stage with the construction's rules and its built graph."""
    if document.graph is None:
        raise ValueError("The asset has no raw graph.")
    twins = built.control_twins() if value.mirrored else None
    root = root_index(built.arrays, value)
    changes = dict(threshold=value.threshold, rules=native_rules(value.rules), twins=twins)
    return replace(
        document.graph, mirrored=value.mirrored, fk_root=root, built=built.arrays, **changes
    )


def root_index(arrays: Any, value: GraphConstruction) -> int | None:
    if value.fk_root is None:
        return None
    identities = control_keys.keys(arrays)
    if value.fk_root not in identities:
        raise ValueError(f"The FK root {value.fk_root.text()} is not in the built graph.")
    return identities.index(value.fk_root)


def shape_state(
    arrays: Any, value: GraphConstruction, rest: graph_shape.RestSurface
) -> scp.ShapeState:
    controls = control_keys.dense(control_keys.keys(arrays), value.controls)
    return scp.ShapeState(controls, value.rotation, surface_settings(value), rest)


def editor_document(
    document: scp.GraphScp, value: GraphConstruction, rest: Any, built: Any
) -> scp.GraphScp:
    """The asset's document carrying the construction, for the graph editor."""
    graph = graph_state(document, value, built)
    return replace(document, graph=graph, shape=shape_state(built.arrays, value, rest))
