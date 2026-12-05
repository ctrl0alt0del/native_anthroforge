"""Express a retained chart frame as local points for the shared pair calculation."""

from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core.attachment_graph import FrameRule
from anthroforge.core.entities import IDENTITY

from . import material_bindings


def frame_points(mesh: Any, reference: Any, binding: Any, flow: bool, cancel: int) -> Any:
    rows = np.array([binding, binding] if flow else [binding], dtype=np.float64)
    rows[:, 15:18] = 0
    if flow:
        rows[1, :6] = rows[0, 6:12]
    frames = material_bindings.frames(reference, mesh, IDENTITY, rows, cancel).reshape(-1, 4, 4)
    origin = frames[0, :3, 3]
    triangle = [origin, origin + frames[0, :3, 0], origin + frames[0, :3, 1]]
    return np.array(triangle + ([frames[1, :3, 3]] if flow else []))


def describe(support: Any, consumer: Any, mesh: Any, reference: Any, cancel: int) -> Any:
    binding = np.array(consumer.records[0])
    flow = consumer.rule == FrameRule.FLOW and binding[6] >= 0
    points = frame_points(mesh, reference, binding, flow, cancel)
    binding[:12] = (0, 1, 2, 1, 0, 0, 3, 3, 3, 1, 0, 0)
    rule = FrameRule.EDGE_FLOW if flow else FrameRule.EDGE
    return replace(support, vertices=points), replace(consumer, rule=rule, records=[binding])


def outputs(reference, current, world, records, cancel):
    from . import surface_poses

    rows = np.array(records, dtype=float, copy=True).reshape(-1, 28)
    if reference is current:
        return surface_poses.resolve(current.array(0), rows, cancel, world).reshape(-1, 16)
    offsets = rows[:, 15:18].copy()
    rows[:, 15:18] = 0
    bases = material_bindings.frames(reference, current, world, rows, cancel).reshape(-1, 4, 4)
    origins = bases[:, :3, 3]
    vertices = np.stack((origins, origins + bases[:, :3, 0], origins + bases[:, :3, 1]), axis=1)
    rows[:, :6] = np.column_stack((np.arange(3*len(rows)).reshape(-1, 3), np.tile((1, 0, 0), (len(rows), 1))))
    rows[:, 15:18] = offsets
    return surface_poses.resolve(vertices.reshape(-1, 3), rows, cancel).reshape(-1, 16)
