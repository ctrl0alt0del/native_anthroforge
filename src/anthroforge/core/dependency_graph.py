"""Immutable output relationships and reusable reverse/cycle indexes."""

from collections import deque
from collections.abc import Iterator, Mapping, Set
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from . import junctions, routing_obstacles, tissue_dependencies
from .construction import Control, Curve
from .curve_dependencies import inputs as curve_path_inputs
from .cycle_analysis import cycles
from .entities import SCP
from .hooks import bound_targets
from .mirror_dependencies import inputs as mirror_inputs
from .mirroring import parse as mirror_instance
from .object_outputs import output
from .objects import ObjectRecord
from .results import Port
from .surfaces import Surface

Edges = Mapping[Port, Set[Port]]


def reverse(edges: Edges) -> dict[Port, set[Port]]:
    result: dict[Port, set[Port]] = {node: set() for node in edges}
    for node, inputs in edges.items():
        for source in inputs:
            result.setdefault(source, set()).add(node)
    return result


def unresolved(edges: Edges, consumers: Edges) -> frozenset[Port]:
    return traversal(edges, consumers)[0]


def traversal(edges: Edges, consumers: Edges) -> tuple[frozenset[Port], Mapping[Port, int]]:
    order: dict[Port, int] = {}
    remaining = {node: len(inputs) for node, inputs in edges.items()}
    ready = deque(node for node, count in remaining.items() if not count)
    while ready:
        node = ready.popleft()
        order[node] = len(order)
        del remaining[node]
        for consumer in consumers[node]:
            remaining[consumer] -= 1
            if not remaining[consumer]:
                ready.append(consumer)
    return frozenset(remaining), MappingProxyType(order)


def frozen(edges: Edges) -> Mapping[Port, frozenset[Port]]:
    return MappingProxyType({key: frozenset(value) for key, value in edges.items()})


@dataclass(frozen=True, slots=True)
class DependencyGraph(Mapping[Port, frozenset[Port]]):
    inputs: Mapping[Port, frozenset[Port]]
    consumers: Mapping[Port, frozenset[Port]]
    blocked: frozenset[Port]
    cycles: tuple[frozenset[Port], ...] = ()
    routing_excluded: Mapping[str, frozenset[str]] = field(default_factory=dict)
    routing_scene: tuple[str, ...] = ()
    order: Mapping[Port, int] = field(default_factory=dict, compare=False, repr=False)

    def __getitem__(self, key: Port) -> frozenset[Port]:
        return self.inputs[key]

    def __len__(self) -> int:
        return len(self.inputs)

    def __iter__(self) -> Iterator[Port]:
        return iter(self.inputs)


def parent_inputs(item: SCP, enabled: bool) -> set[Port]:
    if not item.parent or not enabled:
        return set()
    result = {Port(item.parent, "pose")}
    if item.attachment.parent_instance:
        result.add(Port(item.attachment.parent_instance, "mirror"))
    if item.joint is not None:  # A graph joint reads its parent's graph frames.
        result.add(Port(item.parent, "geometry"))
    return result


def control_inputs(item: Control) -> set[Port]:
    """The followed object's pose, and for a followed graph control its graph's geometry."""
    if not item.follow:
        return set()
    if item.follow_part:
        return {Port(item.follow, "pose"), Port(item.follow, "geometry")}
    return {Port(item.follow, "pose")}


def entity_edges(
    entities: tuple[SCP, ...], enabled: bool, objects: tuple[ObjectRecord, ...] = ()
) -> dict[Port, set[Port]]:
    result: dict[Port, set[Port]] = {}
    for entity in entities:
        pose, geometry = Port(entity.id, "pose"), Port(entity.id, "geometry")
        result[pose] = parent_inputs(entity, enabled)
        result[geometry] = set()  # Hooks add theirs in hook_edges.
    return result


def build(
    entities: tuple[SCP, ...],
    controls: tuple[Control, ...],
    enabled: bool,
    objects: tuple[ObjectRecord, ...] = (),
    shared: tuple[junctions.Junction, ...] = (),
    *, defer_routing: bool = False,
) -> DependencyGraph:
    result = entity_edges(entities, enabled, objects) | object_edges(objects, shared)
    result.update(tissue_dependencies.edges(objects))
    result.update(junctions.edges(shared))
    control_edges(result, controls, objects, entities)
    signature = routing_obstacles.scene_signature(result, entities, objects)
    excluded = {} if defer_routing else routing_obstacles.expanded(result, entities, objects)
    return indexed(result, excluded, signature)


def mirror_edges(edges: dict[Port, set[Port]]) -> dict[Port, set[Port]]:
    owners = {p.owner for p in edges}
    result: dict[Port, set[Port]] = {
        ref: set()
        for values in edges.values()
        for ref in values
        if ref.output == "mirror" and ref.owner in owners
    }
    for ref in set().union(*edges.values()):
        instance = mirror_instance(ref.owner)
        if instance and instance.source in owners and instance.rule in owners:
            result.update(instance_edges(instance, ref))
    return result


def instance_edges(instance: Any, ref: Port) -> dict[Port, set[Port]]:
    plane = Port(instance.rule, "mirror")
    return {
        ref: {Port(instance.source, ref.output), Port(instance.source, "pose"), plane},
        plane: set(),
    }


def control_edges(
    result: dict[Port, set[Port]],
    controls: tuple[Control, ...],
    objects: tuple[ObjectRecord, ...],
    entities: tuple[SCP, ...],
) -> None:
    """Each shared control's own ports, then each hook as a producer of what it binds."""
    for control in controls:
        result[Port(control.id, "control")] = control_inputs(control)
        result[Port(control.id, "pose")] = {Port(control.id, "control")}
    hook_edges(result, controls, objects, entities)


def hook_edges(
    result: dict[Port, set[Port]],
    controls: tuple[Control, ...],
    objects: tuple[ObjectRecord, ...],
    entities: tuple[SCP, ...] = (),
) -> None:
    """A hook is a producer for every object whose elements it binds (specification_052 §6);
    for a graph SCP, of its geometry, whose result then moves the jointed children, and of a
    jointed SCP's pose too, since the joint reads the child's own control frame."""
    outputs = hooked_outputs(objects, entities)
    for control in controls:
        for target in bound_targets(control.bindings) & outputs.keys():
            for port in outputs[target]:
                result.setdefault(port, set()).add(Port(control.id, "control"))


def hooked_outputs(
    objects: tuple[ObjectRecord, ...], entities: tuple[SCP, ...]
) -> dict[str, tuple[Port, ...]]:
    outputs = {item.id: (Port(item.id, output(item)),) for item in objects}
    return outputs | {item.id: hooked_ports(item) for item in entities}


def hooked_ports(item: SCP) -> tuple[Port, ...]:
    geometry = Port(item.id, "geometry")
    return (geometry,) if item.joint is None else (geometry, Port(item.id, "pose"))


def indexed(
    result: dict[Port, set[Port]],
    excluded: dict[str, frozenset[str]] | None = None,
    signature: tuple[str, ...] = (),
) -> DependencyGraph:
    result.update(mirror_edges(result))
    consumers = reverse(result)
    blocked, order = traversal(result, consumers)
    return DependencyGraph(
        frozen(result), frozen(consumers), blocked, cycles(result, consumers),
        routing_excluded=MappingProxyType(excluded or {}),
        routing_scene=signature,
        order=order,
    )


def object_edges(
    objects: tuple[ObjectRecord, ...], shared: tuple[junctions.Junction, ...] = ()
) -> dict[Port, set[Port]]:
    result: dict[Port, set[Port]] = {}
    for item in objects:
        pose = Port(item.id, "pose")
        result[Port(item.id, "local_pose")] = set()
        result[pose] = {Port(item.id, "local_pose")} | (
            {Port(item.parent, "pose")} if item.parent else set()
        )
        result[Port(item.id, output(item))] = construction_inputs(
            item, objects, shared
        ) | mirror_inputs(item)
    return result


def construction_inputs(
    item: ObjectRecord,
    objects: tuple[ObjectRecord, ...],
    shared: tuple[junctions.Junction, ...] = (),
) -> set[Port]:
    if isinstance(item, Curve):
        return curve_path_inputs(item, objects) | junctions.inputs(item, shared)
    if isinstance(item, Surface):
        return set().union(*(curve_inputs(use, objects) for use in item.inputs))
    return tissue_dependencies.inputs(item, objects)


def curve_inputs(use: object, objects: tuple[ObjectRecord, ...]) -> set[Port]:
    from .curve_uses import CurveUse

    assert isinstance(use, CurveUse)
    result = {Port(use.curve, "path")}
    if use.mode == "SHAPE_ONLY":
        return result
    parents = {item.id: item.parent for item in objects}
    key, seen = use.curve, set()
    while key and key != use.reference_frame and key not in seen:
        result.add(Port(key, "local_pose" if key in parents else "pose"))
        seen.add(key)
        key = parents.get(key, "")
    return result
