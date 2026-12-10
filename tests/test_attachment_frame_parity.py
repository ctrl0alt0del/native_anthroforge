"""The shared executor preserves frame, hierarchy and follow semantics on both backends.

Until 0.5.2 these cases compared the executor with the packed native propagation of surface
anchors; SCP surface attachment left in milestone 3 stage D part 3, so origin following is
checked against its closed form instead.
"""

from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from anthroforge.core.entities import IDENTITY, SCP, Attachment
from anthroforge.native import attachment_executor, attachments, scp_attachment_adapter


def captured(session, follow=True):
    parent = SCP("parent", id="p")
    matrix = session.engine.transform([1, 0.2, -0.4, 11, -20, 31, 0.4, -0.6, 1.2])
    settings = Attachment(follow_rotation=follow)
    child = SCP("child", id="c", parent="p", matrix=matrix, attachment=settings)
    return parent, attachments.capture(session.engine, child, parent)


def moved(session, parent, values=(0.2, 0.1, 0.5, 25, 40, -8, 1, 1, 1)):
    """Unit scale: the child follows the parent's rotation and position, never its scale; the
    Blender reference (`test_addon_parity`) covers scaled parents."""
    return replace(parent, matrix=session.engine.transform(list(values)))


def rigid(before, after, child):
    """The child carried rigidly by its parent's change of pose."""
    grid = [np.reshape(m, (4, 4)) for m in (before, after, child)]
    return (grid[1] @ np.linalg.inv(grid[0]) @ grid[2]).reshape(16)


def executed(entities, active, backend):
    graph, errors = scp_attachment_adapter.gather(entities, active, {})
    matrices, status = attachment_executor.execute(graph, Event(), backend)
    assert not errors and not status.any()
    return matrices


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_followed_rotation_carries_the_child_rigidly(session, backend):
    parent, child = captured(session)
    after = moved(session, parent)
    matrices = executed([after, child], {"c"}, backend)
    expected = rigid(parent.matrix, after.matrix, child.matrix)
    np.testing.assert_allclose(matrices[1], expected, atol=1e-9)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_unfollowed_rotation_keeps_the_child_orientation(session, backend):
    parent, child = captured(session, follow=False)
    after = moved(session, parent)
    matrices = executed([after, child], {"c"}, backend)
    linear = np.reshape(matrices[1], (4, 4))[:3, :3]
    np.testing.assert_allclose(linear, np.reshape(child.matrix, (4, 4))[:3, :3], atol=1e-9)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_chain_uses_new_parent_pose_without_readback(session, backend):
    parent, child = captured(session)
    leaf = replace(child, id="leaf", parent="c", matrix=IDENTITY)
    leaf = attachments.capture(session.engine, leaf, child)
    after = moved(session, parent, (1, 2, 3, 10, 20, 30, 1, 1, 1))
    matrices = executed([after, child, leaf], {"c", "leaf"}, backend)
    expected = rigid(parent.matrix, after.matrix, leaf.matrix)
    np.testing.assert_allclose(matrices[2], expected, atol=1e-9)
