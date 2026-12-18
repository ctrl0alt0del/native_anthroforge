"""SCP attachment capture and propagation, without host or UI objects.

A child follows its parent through a graph joint or the parent's origin; the 28-double binding
records where the child stood. SCP surface anchors left in 0.5.2 (milestone 3 stage D part 3).
"""

from collections import deque
from dataclasses import replace
from threading import Event
from typing import Any

import numpy as np

from anthroforge.core import attachment_provenance
from anthroforge.core.entities import SCP

from .construction import matrix as product
from .mesh import GeometryEngine, Mesh, doubles, pointer

ORIGIN = 0, 2, -1  # Parent origin, child origin, no lock.


def capture(
    engine: GeometryEngine,
    child: SCP,
    parent: SCP,
    meshes: dict[str, Mesh] | None = None,
    cancel: int = 0,
    reflection: Any = None,
) -> SCP:
    """The child's origin binding to its (reflected) parent, where the child stands now."""
    binding = origin_binding(engine, child, reflected_parent(engine, child, parent, reflection))
    attachment = replace(child.attachment, binding=binding)
    return replace(child, attachment=attachment, pose_receipt=None)


def origin_binding(engine: GeometryEngine, child: SCP, parent: SCP) -> tuple[float, ...]:
    values = (child.matrix, parent.matrix, child.geometry_offset, parent.geometry_offset)
    arrays, output = [doubles(v) for v in values], np.empty(28)
    engine.check(
        engine.library.af_capture(0, 0, *(pointer(a) for a in arrays), *ORIGIN, pointer(output))
    )
    return tuple(output.tolist())


def reflected_parent(engine: Any, child: SCP, parent: SCP, reflection: Any = None) -> SCP:
    if not child.attachment.parent_instance:
        return parent
    reflection = reflection or (child.pose_receipt.parent_reflection if child.pose_receipt else ())
    if not reflection:
        raise ValueError("Mirrored parent requires its retained reflection frame.")
    return replace(parent, matrix=product(engine, reflection, parent.matrix))


def ordered(entities: tuple[SCP, ...]) -> list[SCP]:
    children: dict[str, list[SCP]] = {}
    for item in entities:
        children.setdefault(item.parent, []).append(item)
    result, pending = [], deque(children.get("", ()))
    while pending:
        item = pending.popleft()
        result.append(item)
        pending.extend(children.get(item.id, ()))
    if len(result) != len(entities):
        raise ValueError("Invalid attachment hierarchy.")
    return result


def propagate(
    engine: GeometryEngine,
    entities: list[SCP],
    meshes: dict[str, Mesh],
    active: set[str],
    cancel: Event,
    reflections: Any = None,
    joints: Any = None,
) -> list[SCP]:
    return resolve_poses(entities, active, cancel, reflections, joints)


def resolve_poses(
    entities: list[SCP], active: set[str], cancel: Event, reflections: Any, joints: Any
) -> list[SCP]:
    """Evaluate captured frame bindings with optional per-child graph joint inputs."""
    active = attachment_provenance.required(entities, active, reflections)
    if not active or cancel.is_set():
        return entities
    results = executed(entities, active, cancel, reflections, joints)
    return attachment_provenance.accepted(results, active, reflections)


def executed(entities: Any, active: Any, cancel: Event, reflections: Any, joints: Any) -> Any:
    from .scp_attachment_adapter import propagate as execute

    return execute(entities, active, cancel, reflections, joints(active) if joints else None)


def move_origin(engine: GeometryEngine, entity: SCP) -> SCP:
    if not entity.attachment.binding:
        raise ValueError("Capture the attachment before moving its origin.")
    arrays = [
        doubles(v) for v in (entity.matrix, entity.geometry_offset, entity.attachment.binding)
    ]
    matrix, offset = np.empty(16), np.empty(3)
    engine.check(
        engine.library.af_move_origin(
            *(pointer(a) for a in arrays), pointer(matrix), pointer(offset)
        )
    )
    return replace(entity, matrix=tuple(matrix.tolist()), geometry_offset=tuple(offset.tolist()))
