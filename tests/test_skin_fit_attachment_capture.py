"""Sampled skin follows real drivers and attached construction in isolation."""

import numpy as np
import pytest

from anthroforge.application import construction_tasks, skin_fit_capture
from anthroforge.core.skin_fitting import Settings
from anthroforge.native.mesh import NativeCancellation
from tests.guide_fixtures import legacy_guides
from tests.shortcut_anchors import reference as property_reference
from tests.test_skin_reference import build, quad_topology

pytestmark = pytest.mark.usefixtures("dense_box_guide")


def reference(session):
    first = session.document.guiding_surface.layers[0]
    session.command("guide.checkpoint.build", checkpoint=first.id)
    session.wait()
    assert all(row["current"] for row in session.command("guide.inspect")["checkpoints"])
    quad_topology(session)
    build(session)


def driver(session, root, child):
    key = session.command("driver.create", value=0.0, dimension="ANGLE")
    for target, expression in (
        (property_reference(root, "rotation", 2), "value"),
        (property_reference(child, "scale"), "1+value/rad"),
    ):
        session.command("driver.formula.add", driver=key, target=target, expression=expression)
    session.wait(5)
    return key


def configured(session, root, child):
    identity = driver(session, root, child)
    reference(session)
    # Compare the same indexed transport used for Calculate Bones and pre-migration edits.
    legacy_guides(session)
    return identity


def test_driver_sampling_matches_explicit_edit(session, assembly):
    root, child = assembly
    identity = configured(session, root, child)
    before = session.document
    token, settings = NativeCancellation(session.engine), Settings(0, 0.1, samples=5)
    arrays, error = skin_fit_capture.capture(
        before, session.resources, session.preferences.value, identity, settings, token
    )
    assert session.document is before and error < 1e-6
    session.command("driver.value", driver=identity, value=0.1)
    session.wait()
    assert session.document.skin.final.asset != before.skin.final.asset
    current = session.assets[session.document.skin.final.asset].mesh.array(0)
    np.testing.assert_allclose(arrays["targets"][-1], current, atol=1e-7)
    assert session.document.entity(child).attachment == before.entity(child).attachment


def test_pose_only_sampling_does_not_reconstruct_providers(session, assembly, monkeypatch):
    root, _ = assembly
    reference(session)
    ref = dict(target=root, path=["transform", "position"], component=1)
    identity = session.command("shortcut.expose", reference=ref)
    calls = []
    observe_construction(monkeypatch, calls)
    settings, token = Settings(0, 0.1, samples=5), NativeCancellation(session.engine)
    skin_fit_capture.capture(
        session.document, session.resources, session.preferences.value, identity, settings, token
    )
    assert not calls, "Pose changes must reuse accepted provider geometry."


def observe_construction(monkeypatch, calls):
    original = construction_tasks.compute_geometry

    def record(session, document, resources, entity, cancel):
        calls.append(entity)
        return original(session, document, resources, entity, cancel)

    monkeypatch.setattr(construction_tasks, "compute_geometry", record)
