"""SCP descriptions and result routing; numerical propagation has no SCP dependency."""

from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core.attachment_graph import Consumer, FrameRule, Gathered, Response, Source
from anthroforge.core.attachment_strategy import uses_deformation_flow
from anthroforge.core.entities import IDENTITY
from anthroforge.core.results import geometry_asset

from . import attachment_domains, attachment_executor, material_frame_adapter, triangle_material
from .attachment_program import validated_records


def offset_matrix(value: Any) -> Any:
    result = np.eye(4)
    result[:3, 3] = value
    return result.reshape(16)


def source(child: Any, parent: Any, meshes: Any, reflection: Any) -> Source:
    vertices, domain = surface(child, parent, meshes)
    return Source(
        child.id + ":support",
        parent.id,
        vertices,
        reflection,
        offset_matrix(parent.geometry_offset),
        domain,
    )


def surface(child: Any, parent: Any, meshes: Any) -> Any:
    if child.attachment.parent_mode != "SURFACE_NEAREST":
        return (), ""
    mesh = meshes[geometry_asset(parent)]
    reference = meshes[child.attachment.material_asset or geometry_asset(parent)]
    domain = attachment_domains.require(mesh, reference, parent, child.attachment.material_domain)
    return mesh.array(0), domain


def consumer(child: Any, parent: Any, support: Source) -> Consumer:
    rule = FrameRule.ORIGIN
    if child.attachment.parent_mode == "SURFACE_NEAREST":
        rule = FrameRule.FLOW if uses_deformation_flow(child, parent) else FrameRule.HINT
    return Consumer(
        child.id,
        (child.id,),
        support.key,
        [child.attachment.binding],
        Response.FRAME,
        rule,
        child.attachment.follow_rotation,
        support.domain,
    )


def description(child: Any, parent: Any, meshes: Any, reflection: Any, cancel: int) -> Any:
    support = source(child, parent, meshes, reflection)
    row = consumer(child, parent, support)
    validated_records(row, support)
    if row.rule and child.attachment.material_asset:
        mesh = meshes[geometry_asset(parent)]
        reference = meshes[child.attachment.material_asset]
        if triangle_material.present(reference) or triangle_material.present(mesh):
            return material_frame_adapter.describe(support, row, mesh, reference, cancel)
    return support, row


def gather(entities: Any, meshes: Any, active: set[str], reflections: Any, cancel: int = 0) -> Any:
    lookup = {row.id: row for row in entities}
    sources, consumers, errors = [], [], {}
    for child in children(entities, active):
        try:
            frame = reflections.get(child.id, IDENTITY)
            support, row = description(child, lookup[child.parent], meshes, frame, cancel)
            sources.append(support)
            consumers.append(row)
        except (ValueError, KeyError) as error:
            errors[child.id] = str(error)
    failed = frozenset(errors) | frozenset(e.id for e in entities if e.status == "failed")
    return Gathered(
        {e.id: e.matrix for e in entities}, tuple(sources), tuple(consumers), failed
    ), errors


def children(entities: Any, active: set[str]) -> Any:
    return (e for e in entities if e.id in active and e.parent and e.attachment.binding)


def compatible_receipts(entities: Any, meshes: Any, active: Any) -> set[str]:
    parents = {item.id: item for item in entities}
    result = set()
    for item in children(entities, active):
        receipt = item.pose_receipt
        if receipt is None or receipt.evaluator_version != 1:
            continue
        settings = receipt.effective or item.attachment
        keys = (settings.material_asset, geometry_asset(parents[item.parent]))
        if settings.parent_mode != "SURFACE_NEAREST" or not settings.material_asset:
            result.add(item.id)
        elif all(key in meshes and not triangle_material.present(meshes[key]) for key in keys):
            result.add(item.id)
    return result


def propagate(entities: Any, meshes: Any, active: Any, cancel: Any, reflections: Any) -> Any:
    graph, errors = gather(
        entities, meshes, active, reflections or {}, getattr(cancel, "handle", 0)
    )
    destinations = tuple(e.id for e in entities)
    matrices, status = attachment_executor.outputs(graph, destinations, cancel)
    return [
        resolved(e, matrices[i], status[i], errors) if e.id in active else e
        for i, e in enumerate(entities)
    ]


def resolved(entity: Any, matrix: Any, status: int, errors: Any) -> Any:
    message = errors.get(entity.id, entity.error) if status else ""
    if status and not message:
        message = "Attachment or an upstream attachment failed; recapture or change anchor."
    return replace(
        entity, matrix=tuple(matrix), status="failed" if status else "ready", error=message
    )
