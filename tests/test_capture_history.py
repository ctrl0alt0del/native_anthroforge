"""Bind-time material captures cannot leak from later parent poses into historical state."""

import numpy as np

from anthroforge.core.fibers import AttachedCurve
from tests.test_creation_invalidation import create, hold
from tests.test_fiber_creation import path


def test_fiber_history_preserves_shape_after_parent_motion_during_capture(session, monkeypatch):
    from anthroforge.application import fiber_tasks

    source, request, _ = create(session, "fiber")
    _, release = hold(monkeypatch, fiber_tasks)
    request()
    parent = session.document.entities[0].id
    session.command("scp.transform", entity=parent, values=[0, 0, 1, 0, 0, 0, 1, 1, 1])
    release.set()
    session.wait()
    fiber = next(item for item in session.document.objects if isinstance(item, AttachedCurve))
    session.navigate(-1)
    session.wait()
    assert source == fiber.id and isinstance(session.document.object(source), AttachedCurve)
    verify_future_fiber_capture(session, fiber.id, parent)


def verify_future_fiber_capture(session, fiber, parent):
    session.navigate(1)
    session.wait()
    before = path(session, fiber)
    session.command("scp.transform", entity=parent, values=[0, 0, 1.1, 0, 0, 0, 1, 1, 1])
    session.wait()
    np.testing.assert_allclose(
        path(session, fiber)[:, :3], before[:, :3] + [0, 0, 0.1], atol=1e-10
    )
