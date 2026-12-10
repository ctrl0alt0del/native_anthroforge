"""Real routed fibers retain exact surfaces and the tissue goals bound to them."""

import numpy as np
import pytest

from tests import routed_surface_scene as scene
from tests.test_tissue_workflow import roundtrip

pytestmark = pytest.mark.routed


def attached_exact_surface(session):
    objects = scene.create(session)
    target = session.command("tissue.create", source=objects["exact"], preset="CUSTOM")
    session.wait()
    child = scene.static_tissue(session)
    roles = ("TISSUE_BASE", "TISSUE_FINAL")
    objects["attached"] = [scene.goal(session, child, target, role) for role in roles]
    objects["target"], objects["child"] = target, child
    return objects


def assert_bindings_ready(session, objects):
    """The child's goals are unchanged and its rest surface is current."""
    item = session.document.object(objects["child"])
    assert item.intrinsic_result.status == "ready", item.intrinsic_result.error
    assert all(goal in item.constraints for goal in objects["attached"])
    mesh = session.assets[item.intrinsic_result.asset].mesh.array(0)
    assert np.isfinite(mesh).all()
    return mesh


@pytest.mark.parametrize("backend", ["CUSTOM", "PIQP"])
def test_exact_fiber_surface_bindings_survive_growth_shrink_and_reopen(session, tmp_path, backend):
    session.command("preferences.set", routing_backend=backend)
    objects = attached_exact_surface(session)
    initial = assert_bindings_ready(session, objects)
    scene.move(session, objects["supports"][-1], [0, 0, 0])
    assert_bindings_ready(session, objects)
    roundtrip(session, tmp_path / "adaptive-exact.anthroforge")
    scene.move(session, objects["supports"][-1], [0, 0, 3])
    np.testing.assert_allclose(assert_bindings_ready(session, objects), initial, atol=1e-8)
    assert not session.scheduler.errors


@pytest.mark.parametrize("backend", ["CUSTOM", "PIQP"])
def test_exact_fiber_surface_bindings_survive_undo_redo(session, backend):
    session.command("preferences.set", routing_backend=backend)
    objects = attached_exact_surface(session)
    scene.move(session, objects["supports"][-1], [0, 0, 0])
    assert_bindings_ready(session, objects)
    session.command("undo")
    session.wait()
    assert_bindings_ready(session, objects)
    session.command("redo")
    session.wait()
    assert_bindings_ready(session, objects)
