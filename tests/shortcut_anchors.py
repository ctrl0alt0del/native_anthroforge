"""Retained-binding measurements shared by the shortcut and skin sampling tests."""

import numpy as np

from anthroforge.application import graph_hooks, joint_operations
from anthroforge.application.graph_joints import ANCHOR, transformed


def reference(target, field="scale", component=0):
    return dict(target=target, path=["transform", field], component=component)


def retained_anchor(session, child):
    """The child's bound point (its joint anchor, or its origin) in its parent's frame."""
    item = session.document.entity(child)
    parent = np.asarray(session.document.entity(item.parent).matrix).reshape(4, 4)
    point = np.append(anchor_world(session, item), 1.0)
    return tuple(map(float, np.linalg.solve(parent, point)[:3]))


def anchor_world(session, item):
    """A joint holds a point of the child's control frame (binding 18-20) at its parent."""
    if item.joint is None:
        return np.asarray(item.matrix).reshape(4, 4)[:3, 3]
    hooked = graph_hooks.hooked(session.engine, session.document, item, session.assets)
    frames = joint_operations.frames(session.engine, hooked, session.assets)
    index = frames.index(item.joint.child)
    anchor = np.asarray(item.attachment.binding[ANCHOR : ANCHOR + 3])
    local = frames.origins[index] + frames.axes[index] @ anchor
    return transformed(joint_operations.world(item), local)
