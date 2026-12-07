"""Describe a collection of points driven by weighted sums of fixed surface frames."""

from typing import Any

import numpy as np

from anthroforge.core.attachment_graph import FrameRule, Gathered, OffsetTransport, PointSum, point_response
from anthroforge.core.entities import IDENTITY


def layout(arrays: Any, count: int) -> tuple[Any, Any]:
    ids, targets = np.asarray(arrays["point_ids"]), np.asarray(arrays["targets"])
    if ids.ndim != 1 or targets.shape != ids.shape or not np.isfinite(ids).all():
        raise ValueError("Point attachment rows need matching point and source indices.")
    if np.any(ids != np.floor(ids)) or np.any(ids < 0) or np.any(ids >= len(arrays["vertices"])):
        raise ValueError("Point attachment output index is invalid.")
    if not np.isfinite(targets).all() or np.any(targets != np.floor(targets)):
        raise ValueError("Point attachment source index must be an integer.")
    if np.any(targets < 0) or np.any(targets >= count):
        raise ValueError("Point attachment source is missing.")
    return ids.astype(np.int32), targets.astype(np.int32)


def poses(keys: Any, positions: Any) -> dict[str, Any]:
    matrices = np.tile(IDENTITY, (len(keys), 1))
    matrices[:, [3, 7, 11]] = positions
    return dict(zip(keys, matrices, strict=True))


def consumers(sources: Any, targets: Any, inputs: Any, bindings: Any,
              offset_transport: OffsetTransport, rule: FrameRule) -> tuple[Any, ...]:
    if np.asarray(bindings).shape != (len(inputs), 28):
        raise ValueError("Point attachment bindings must match its frames.")
    result = []
    for i, source in enumerate(sources):
        selected = np.flatnonzero(targets == i)
        if len(selected):
            outputs = tuple(inputs[j] for j in selected)
            consumer = point_response("resolve:" + source.key, outputs, source,
                                      bindings[selected], offset_transport, rule)
            result.append(consumer)
    return tuple(result)


def summed(arrays: Any, ids: Any, inputs: Any, outputs: Any) -> PointSum:
    order = np.argsort(ids, kind="stable")
    counts = np.bincount(ids, minlength=len(outputs))
    if np.any(counts == 0):
        raise ValueError("Point attachment output has no frame.")
    offsets = np.r_[0, np.cumsum(counts)]
    return PointSum("sum:points", outputs, tuple(inputs[i] for i in order), offsets,
                    arrays["weights"][order], arrays["references"][order], arrays["vertices"])


def output_keys(count: int) -> tuple[str, ...]:
    return tuple("point:" + str(i) for i in range(count))


def gather(frames: Any, sources: Any, arrays: Any,
           offset_transport: OffsetTransport = OffsetTransport.RIGID,
           rule: FrameRule = FrameRule.EDGE) -> Gathered:
    ids, targets = layout(arrays, len(sources))
    inputs = tuple("support:" + str(i) for i in range(len(ids)))
    outputs = output_keys(len(arrays["vertices"]))
    nodes = consumers(sources, targets, inputs, arrays["bindings"], offset_transport, rule)
    total = summed(arrays, ids, inputs, outputs)
    matrices = frames | poses(outputs, arrays["vertices"]) | poses(inputs, arrays["references"])
    return Gathered(matrices, sources, nodes, sums=(total,))
