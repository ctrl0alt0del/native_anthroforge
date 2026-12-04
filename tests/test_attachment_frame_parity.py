"""The shared executor preserves frame, hierarchy, reflection and follow semantics."""

from dataclasses import replace
from pathlib import Path
from threading import Event

import numpy as np
import pytest

from anthroforge.core.entities import IDENTITY, SCP, Attachment
from anthroforge.native import attachment_executor, attachments, scp_attachment_adapter


def captured(session, mode, follow, strategy):
    mesh = session.engine.import_mesh(Path("examples/primitives/cube.obj"), 1, False)
    parent = SCP("parent", id="p", asset="mesh")
    matrix = session.engine.transform([1, 0.2, -0.4, 11, -20, 31, 0.4, -0.6, 1.2])
    settings = Attachment(parent_mode=mode, follow_rotation=follow, strategy=strategy)
    child = SCP("child", id="c", parent="p", asset="mesh", matrix=matrix, attachment=settings)
    meshes = dict(mesh=mesh)
    return parent, attachments.capture(session.engine, child, parent, meshes), meshes


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
@pytest.mark.parametrize("mode", ["SURFACE_NEAREST", "OBJECT_ORIGIN"])
@pytest.mark.parametrize("follow", [False, True])
@pytest.mark.parametrize("strategy", ["STABLE_SURFACE", "DEFORMATION_FLOW"])
def test_frame_matches_existing_numerical_behavior(session, backend, mode, follow, strategy):
    parent, child, meshes = captured(session, mode, follow, strategy)
    parent = replace(
        parent, matrix=session.engine.transform([0.2, 0.1, 0.5, 25, 40, -8, 1.4, -0.7, 1.1])
    )
    entities = [parent, child]
    expected = attachments.packed(entities, meshes, {"c"})
    attachments.apply_batch(session.engine, expected, 2, Event())
    graph, errors = scp_attachment_adapter.gather(entities, meshes, {"c"}, {})
    matrices, status = attachment_executor.execute(graph, Event(), backend)
    assert not errors and not status.any()
    np.testing.assert_allclose(matrices, expected["matrices"], atol=1e-12)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_chain_uses_new_parent_pose_without_readback(session, backend):
    parent, child, meshes = captured(session, "SURFACE_NEAREST", True, "STABLE_SURFACE")
    leaf = replace(child, id="leaf", parent="c", matrix=IDENTITY)
    leaf = attachments.capture(session.engine, leaf, child, meshes)
    parent = replace(parent, matrix=session.engine.transform([1, 2, 3, 10, 20, 30, 1, 1, 1]))
    entities, active = [parent, child, leaf], {"c", "leaf"}
    expected = attachments.packed(entities, meshes, active)
    attachments.apply_batch(session.engine, expected, 3, Event())
    graph, _ = scp_attachment_adapter.gather(entities, meshes, active, {})
    matrices, status = attachment_executor.execute(graph, Event(), backend)
    assert not status.any()
    np.testing.assert_allclose(matrices, expected["matrices"], atol=1e-12)
