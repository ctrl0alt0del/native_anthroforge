"""Gather and resolve independent material frames on one accepted mesh."""

from anthroforge.core.attachment_graph import Gathered, Source, point_response
from anthroforge.core.entities import IDENTITY

from . import attachment_executor
from .mesh import NativeCancellation


def resolve(vertices, records, cancel=0, transform=IDENTITY):
    import numpy as np
    if not len(records):
        return np.empty((0, 4, 4))
    keys = tuple(str(i) for i in range(len(records)))
    source = Source("s", "p", vertices, IDENTITY, IDENTITY)
    seeds = dict.fromkeys(keys, IDENTITY)
    seeds["p"] = transform
    node = point_response("r", keys, source, records)
    graph = Gathered(seeds, (source,), (node,))
    matrices, status = attachment_executor.outputs(graph, keys, NativeCancellation.event(cancel))
    if status.any():
        raise ValueError("A required material frame failed to resolve.")
    return matrices.reshape(-1, 4, 4)
