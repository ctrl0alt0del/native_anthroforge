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
