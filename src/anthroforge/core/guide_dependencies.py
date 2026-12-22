"""Guided construction reads the skeletal surface, which cannot depend on tissue."""

from collections import deque
from typing import Any

from . import (
    attachment_references,
    curve_dependencies,
    dependency_graph,
    guide_support,
    routing_obstacles,
)
from .construction import Curve
from .points import Anchor, Point
from .results import Port
from .surfaces import Surface
from .tissues import TissueVCP


def extend(document: Any, graph: dependency_graph.DependencyGraph) -> dependency_graph.DependencyGraph:
    inputs = {key: set(value) for key, value in graph.items()}
    root = guide_support.port(document, document.guiding_surface.layers[0].id)
    bones = {Port(e.id, role) for e in document.entities for role in ("geometry", "pose")}
    inputs[root] = physical_ports(document, document.guiding_surface.layers[0], bones)
    add_layer_edges(document, inputs)
    add_layer_aliases(document, inputs)
    add_construction_edges(document, inputs)
    excluded = routing_obstacles.expanded(inputs, document.entities, document.objects)
    validate(document, inputs, bones, root)
    result = dependency_graph.indexed(inputs, excluded, graph.routing_scene)
    for cycle in result.cycles:
        if any(p.owner == root.owner and p.output.startswith("skin_layer_") for p in cycle):
            raise ValueError("Cyclic guiding surface dependency: " + ", ".join(p.owner for p in cycle))
    return result


def physical_ports(document, row, default):
    if not row.sources:
        return default
    from .mirroring import source

    ids = {source(key) for key in row.sources}
    return {Port(e.id, kind) for e in document.entities if e.id in ids
        for kind in ("geometry", "pose")}


def add_layer_edges(document: Any, inputs: Any) -> None:
    layers = document.guiding_surface.layers
    records = {item.id: item for item in document.objects}
    supports: dict[str, set[Port]] = {}
    for item in document.objects:
        if isinstance(item, TissueVCP) and item.source in records and item.id not in document._excluded_tissues:
            support = guide_support.identity(records[item.source])
            supports.setdefault(support, set()).add(Port(item.id, "final"))
    for parent, child in zip(layers, layers[1:], strict=False):
        required = () if child.fill else supports.get(parent.id, ())
        if child.enclosure:
            required = physical_ports(document, child, ())
        inputs[guide_support.port(document, child.id)] = {guide_support.port(document,
            parent.id), *required}
    inputs[Port(str(document.id), "skin_envelope")] = {guide_support.port(document, layers[-1].id)}


def add_layer_aliases(document: Any, inputs: Any) -> None:
    """A referenced layer's alias reads its output; a missing layer is refused here.

    Only referenced layers get one: a guide consumer makes skeletal edits rebuild the guide.
    """
    for layer in referenced_layers(document):
        inputs[Port(layer, "guide_layer")] = {guide_support.port(document, layer)}


def referenced_layers(document: Any) -> set[str]:
    layers: set[str] = set()
    for item in document.objects:
        refs = curve_dependencies.references(item) if isinstance(item, Curve) else set()
        refs |= set(attachment_references.references(item))
        layers.update(ref.target for ref in refs if ref.role == "GUIDE_LAYER")
    return layers


def add_construction_edges(document: Any, inputs: Any) -> None:
    for item in document.objects:
        key = guide_support.identity(item, document.guiding_surface.layers[0].id)
        guide = guide_support.port(document, key)
        if isinstance(item, Curve) and item.engine == "GEODESIC":
            inputs[Port(item.id, "path")].update((guide, Port(item.id, "pose")))
        if isinstance(item, Surface) and item.guide_interior:
            inputs.setdefault(Port(item.id, "geometry"), set()).add(guide)
        if isinstance(item, Point) and item.guide:
            inputs.setdefault(Port(item.id, "point"), set()).add(guide)
        if isinstance(item, Anchor):
            inputs.setdefault(Port(item.id, "binding"), set()).update((guide, Port(item.source, "point"), Port(item.source, "pose")))


def validate(document: Any, inputs: Any, bones: set[Port], guide: Port) -> None:
    tissues = {item.id for item in document.objects if isinstance(item, TissueVCP)}
    seen: dict[Port, Port | None] = {port: None for port in bones}
    queue = deque(sorted(bones, key=lambda p: (p.owner, p.output)))
    while queue:
        port = queue.popleft()
        if port.owner in tissues or port == guide:
            raise ValueError("Invalid SCP guide dependency: " + chain(document, seen, port))
        for target in sorted(inputs.get(port, ()), key=lambda p: (p.owner, p.output)):
            if target not in seen:
                seen[target] = port
                queue.append(target)


def chain(document: Any, seen: Any, port: Port) -> str:
    labels = {item.id: item.name for item in (*document.entities, *document.controls, *document.objects)}
    labels[str(document.id)] = "Guiding Surface"
    result = []
    current: Port | None = port
    while current is not None:
        result.append(f"{labels.get(current.owner, current.owner)} ({current.output})")
        current = seen[current]
    return " -> ".join(reversed(result))
