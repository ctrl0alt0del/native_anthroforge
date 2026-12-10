"""Where a child meets its parent, in world space: the two joined graph controls' origins, or
the child's and the parent's origins when the child follows its parent's origin."""

from typing import Any

import numpy as np

from anthroforge.core.joints import graph_pair
from anthroforge.native.attachments import reflected_parent

from . import graph_hooks, joint_operations
from .graph_joints import transformed


def ends(context: Any, item: Any) -> list[float]:
    """The child end then the parent end, six doubles; context: engine, document, resources."""
    parent = context.document.index.entities.get(item.parent)
    if parent is None or not item.attachment.binding:
        raise ValueError(f"{item.name} needs a captured parent attachment.")
    parent = reflected_parent(context.engine, item, parent)
    if item.joint is not None and graph_pair(item, parent):
        return joint_ends(context, item, parent)
    return [*np.reshape(item.matrix, (4, 4))[:3, 3], *np.reshape(parent.matrix, (4, 4))[:3, 3]]


def joint_ends(context: Any, item: Any, parent: Any) -> list[float]:
    engine, document, assets = context.engine, context.document, context.resources.meshes
    result: list[Any] = []
    for side, key in ((item, item.joint.child), (parent, item.joint.parent)):
        hooked = graph_hooks.hooked(engine, document, side, assets)
        frames = joint_operations.frames(engine, hooked, assets)
        result.extend(transformed(joint_operations.world(side), frames.origins[frames.index(key)]))
    return [float(v) for v in result]
