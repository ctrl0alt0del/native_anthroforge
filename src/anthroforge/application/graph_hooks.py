"""Hooks on graph SCP controls (specification_052 §6, Q28): offsets join the control values.

A bound control's position moves by the hook's weighted motion, the same strength x weight x
(H . B^-1 . p - p) as every hook element, taken at the control's point after its authored edit
and brought into the SCP's local frame. The hook's scale multiplies the control's cross-section
scale. The result is a construction for evaluation only: skinning, the mesh and joints read it,
and nothing writes it back to the document.
"""

from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core.entities import SCP
from anthroforge.core.graph_construction import GraphConstruction
from anthroforge.core.graph_controls import ControlKey, parse
from anthroforge.core.hooks import ElementRef
from anthroforge.native.bone_skin import REST_CONTROL

from . import graph_skin_cache, hook_evaluation
from .object_frames import Frames


def hooked(engine: Any, document: Any, entity: SCP, assets: Any) -> SCP:
    """The SCP with every enabled hook's effect on its graph controls."""
    bound = graph_bindings(document, entity.id)
    asset = assets.get(getattr(entity.primitive, "source", ""))
    if entity.construction is None or not bound or asset is None:
        return entity
    value = hooked_construction(engine, document, entity, asset, bound)
    return replace(entity, construction=value)


def hooked_all(engine: Any, document: Any, entities: Any, assets: Any) -> list[SCP]:
    return [hooked(engine, document, item, assets) for item in entities]


def graph_bindings(document: Any, target: str) -> list[Any]:
    rows = hook_evaluation.bound(document, target)
    return [(control, b) for control, b in rows if b.element.kind == "GRAPH"]


def hooked_construction(
    engine: Any, document: Any, entity: SCP, asset: Any, bound: list[Any]
) -> GraphConstruction:
    value = entity.construction
    assert value is not None
    keys = list(dict.fromkeys(parse(b.element.part) for _, b in bound))
    deltas = displacements(engine, document, entity, asset, keys)
    rows = dict(value.controls)
    for key in keys:
        rows[key] = moved_row(
            rows.get(key, REST_CONTROL), deltas[key], scale(engine, document, entity.id, key)
        )
    return replace(value, controls=tuple(rows.items()))


def displacements(
    engine: Any, document: Any, entity: SCP, asset: Any, keys: list[ControlKey]
) -> dict[ControlKey, Any]:
    """Per control, the hooks' motion of its point, in the SCP's local frame."""
    world, value = local_to_world(entity), entity.construction
    assert value is not None
    frames = graph_skin_cache.frames(engine, asset, value)
    points = {key: world[:3, :3] @ frames.frame(key)[:3, 3] + world[:3, 3] for key in keys}
    elements = {element(entity.id, key): points[key] for key in keys}
    moved = hook_evaluation.offset(engine, document, elements)
    inverse = np.linalg.inv(world[:3, :3])
    return {
        key: inverse @ (np.asarray(moved[element(entity.id, key)]) - points[key]) for key in keys
    }


def scale(engine: Any, document: Any, entity: str, key: ControlKey) -> float:
    """The product of each binding's weighted hook scale for this control."""
    target, factor = element(entity, key), 1.0
    for control, binding in hook_evaluation.bound(document, entity):
        if binding.element == target:
            frame = Frames(engine, document).world(control.id)
            motion = np.reshape(hook_evaluation.relative(engine, frame, binding.bind), (4, 4))
            uniform = float(np.cbrt(abs(np.linalg.det(motion[:3, :3]))))
            factor *= 1 + control.strength * binding.weight * (uniform - 1)
    return factor


def moved_row(row: Any, delta: Any, factor: float) -> tuple[float, ...]:
    values = [float(v) for v in row]
    values[:3] = [values[i] + float(delta[i]) for i in range(3)]
    values[6] *= factor
    return tuple(values)


def element(entity: str, key: ControlKey) -> ElementRef:
    return ElementRef("GRAPH", entity, key.text())


def local_to_world(entity: SCP) -> Any:
    """Geometry to world: the pose, then the geometry offset (as joints read it)."""
    offset = np.eye(4)
    offset[:3, 3] = entity.geometry_offset
    return np.reshape(entity.matrix, (4, 4)) @ offset


def control_frame(
    engine: Any, document: Any, entity: SCP, assets: Any, part: str
) -> tuple[float, ...]:
    """A graph control's world frame after its authored edit and the hooks on its graph."""
    item = hooked(engine, document, entity, assets)
    value = item.construction
    if value is None:
        raise ValueError(f"{entity.name} is not a graph SCP.")
    asset = assets[getattr(item.primitive, "source", "")]
    local = graph_skin_cache.frames(engine, asset, value).frame(parse(part))
    return tuple((local_to_world(item) @ local).reshape(-1).tolist())


def authored(evaluated: list[SCP], entities: Any) -> list[SCP]:
    """Evaluated SCPs with their authored constructions back, so no hook offset is stored."""
    return [
        replace(item, construction=source.construction)
        for item, source in zip(evaluated, entities, strict=True)
    ]


def capture_child(
    engine: Any,
    document: Any,
    child: SCP,
    parent: SCP,
    assets: Any,
    cancel: int = 0,
    reflection: Any = None,
) -> SCP:
    """The joint or origin capture against the hooked graphs, keeping the authored child."""
    from . import joint_operations

    sides = hooked(engine, document, child, assets), hooked(engine, document, parent, assets)
    captured = joint_operations.capture_child(engine, *sides, assets, cancel, reflection)
    return replace(captured, construction=child.construction)
