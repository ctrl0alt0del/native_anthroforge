"""A source Fiber may bind to a reflected support without editing that instance."""

import pytest

from anthroforge.core.mirroring import MirrorInstance
from tests.test_fiber_creation import bind


def reflected_support(session, assembly):
    root, child = assembly
    session.command("mirror.configure", target=root, enabled=True)
    points = [dict(position=p) for p in [[-0.4, 0, 0.7], [0.4, 0, 0.7]]]
    curve = session.command("curve.create", points=points)
    session.wait()
    fiber = bind(session, child, curve)
    return root, child, fiber


def test_reflected_support_assignment_keeps_instance_edits_read_only(session, assembly):
    root, child, fiber = reflected_support(session, assembly)
    target = MirrorInstance(child, root).id
    session.command("construction.curve.binding.set", curve=fiber.id, point=fiber.points[0].id, target=target)
    session.wait()
    updated = session.document.object(fiber.id)
    assert updated.result.status == "ready", updated.result.error
    assert updated.bindings[0].target == child and updated.bindings[0].instance == root
    mirrored = MirrorInstance(fiber.id, root).id
    with pytest.raises(ValueError, match="read-only"):
        session.command("construction.curve.binding.set", curve=mirrored, point=fiber.points[0].id, target=child)
