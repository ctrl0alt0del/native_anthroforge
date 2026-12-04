"""Pinned owner placement describes numerical dependencies without actor-specific kernels."""

from dataclasses import replace
from threading import Event
from typing import Any

import numpy as np

from anthroforge.core.attachment_graph import (
    Consumer,
    FrameRule,
    Gathered,
    Response,
    Source,
    point_response,
)
from anthroforge.core.entities import IDENTITY
from anthroforge.core.results import geometry_asset

from . import attachment_domains, attachment_executor, shortcut_attachments
from .mesh import pointer
from .scp_attachment_adapter import offset_matrix


def local_anchor(engine: Any, child: Any, parent: Any, meshes: Any, anchor: Any) -> Any:
    inputs = replace(child, matrix=IDENTITY), replace(parent, matrix=IDENTITY)
    args = shortcut_attachments.arguments(
        *inputs, meshes, (anchor.mode, anchor.index, anchor.fallback)
    )
    output = np.empty(3)
    engine.check(engine.library.af_shortcut_owner_anchor(*args, pointer(output)))
    return output


def material(child: Any, meshes: Any, anchor: Any) -> tuple[Source, Consumer]:
    mesh = meshes[geometry_asset(child)]
    domain = attachment_domains.require(mesh, meshes[anchor.material_asset], child)
    source = Source(
        "local", "identity", mesh.array(0), IDENTITY, offset_matrix(child.geometry_offset), domain
    )
    output = point_response("local-anchor", ("anchor",), source, [anchor.material_binding])
    return source, output


def gather(engine: Any, child: Any, parent: Any, meshes: Any, anchor: Any) -> Gathered:
    poses = dict(parent=parent.matrix, result=child.matrix, identity=IDENTITY, anchor=IDENTITY)
    sources = [Source("parent", "parent", (), IDENTITY, IDENTITY)]
    records, consumers = np.zeros((1, 28)), []
    records[0, 3:6] = anchor.parent_local
    if anchor.material_asset:
        support, response = material(child, meshes, anchor)
        sources.append(support)
        consumers.append(response)
    else:
        records[0, :3] = local_anchor(engine, child, parent, meshes, anchor)
    consumers.append(pin(records, "anchor" if anchor.material_asset else ""))
    return Gathered(poses, tuple(sources), tuple(consumers))


def pin(records: Any, anchor: str) -> Consumer:
    return Consumer(
        "pin", ("result",), "parent", records, Response.PIN, FrameRule.ORIGIN, anchor=anchor
    )


def backsolve(engine: Any, child: Any, parent: Any, meshes: Any, anchor: Any) -> Any:
    graph = gather(engine, child, parent, meshes, anchor)
    matrices, status = attachment_executor.outputs(graph, ("result",), Event())
    if status.any():
        raise ValueError("Cannot resolve retained shortcut owner anchor.")
    return tuple(matrices[0])
