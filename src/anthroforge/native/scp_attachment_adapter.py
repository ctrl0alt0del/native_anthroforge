"""SCP descriptions and result routing; numerical propagation has no SCP dependency.

A child follows its parent's origin (ORIGIN) or, through a graph joint, its parent's published
control frames (GRAPH). Surface rules for SCPs left in 0.5.2 (milestone 3 stage D part 3).
"""

from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core.attachment_graph import Consumer, FrameRule, Gathered, Response, Source
from anthroforge.core.entities import IDENTITY

from . import attachment_executor
from .attachment_program import validated_records


def offset_matrix(value: Any) -> Any:
    result = np.eye(4)
    result[:3, 3] = value
    return result.reshape(16)


def origin(child: Any, parent: Any, reflection: Any) -> Any:
    """The parent's origin: the child keeps the pose its binding recorded relative to it."""
    support = Source(
        child.id + ":support", parent.id, (), reflection, offset_matrix(parent.geometry_offset)
    )
    return consumer(child, support, child.attachment.binding, FrameRule.ORIGIN)


def joint(child: Any, parent: Any, inputs: Any, reflection: Any) -> Any:
    """A graph joint: the parent's published control frames and the child's resolved record."""
    points, record = inputs
    after = offset_matrix(parent.geometry_offset)
    support = Source(child.id + ":graph", parent.id, points, reflection, after)
    return consumer(child, support, record, FrameRule.GRAPH)


def consumer(child: Any, support: Source, record: Any, rule: FrameRule) -> Any:
    """The child's one frame row, read from its support by the given rule."""
    row = Consumer(
        child.id,
        (child.id,),
        support.key,
        [record],
        Response.FRAME,
        rule,
        child.attachment.follow_rotation,
    )
    validated_records(row, support)
    return support, row


def gather(entities: Any, active: set[str], reflections: Any, joints: Any = None) -> Any:
    rows, errors = collected(entities, active, reflections, joints or ({}, {}))
    sources, consumers = (tuple(r[0] for r in rows), tuple(r[1] for r in rows))
    failed = frozenset(errors) | frozenset(e.id for e in entities if e.status == "failed")
    return Gathered(
        {e.id: e.matrix for e in entities}, tuple(sources), tuple(consumers), failed
    ), errors


def collected(
    entities: Any, active: set[str], reflections: Any, joints: Any
) -> tuple[list[Any], dict[str, str]]:
    lookup, (inputs, failures) = {row.id: row for row in entities}, joints
    rows, errors = [], dict(failures)
    for child in children(entities, active):
        if child.id in failures:
            continue
        try:
            rows.append(described(child, lookup[child.parent], reflections, inputs))
        except (ValueError, KeyError) as error:
            errors[child.id] = str(error)
    return rows, errors


def described(child: Any, parent: Any, reflections: Any, joints: Any) -> Any:
    frame = reflections.get(child.id, IDENTITY)
    if child.id in joints:
        return joint(child, parent, joints[child.id], frame)
    return origin(child, parent, frame)


def children(entities: Any, active: set[str]) -> Any:
    return (e for e in entities if e.id in active and e.parent and e.attachment.binding)


def propagate(entities: Any, active: Any, cancel: Any, reflections: Any, joints: Any = None) -> Any:
    graph, errors = gather(entities, active, reflections or {}, joints)
    destinations = tuple(e.id for e in entities)
    matrices, status = attachment_executor.outputs(graph, destinations, cancel)
    return [
        resolved(e, matrices[i], status[i], errors) if e.id in active else e
        for i, e in enumerate(entities)
    ]


def resolved(entity: Any, matrix: Any, status: int, errors: Any) -> Any:
    message = errors.get(entity.id, entity.error) if status else ""
    if status and not message:
        message = "Attachment or an upstream attachment failed; recapture."
    return replace(
        entity, matrix=tuple(matrix), status="failed" if status else "ready", error=message
    )
