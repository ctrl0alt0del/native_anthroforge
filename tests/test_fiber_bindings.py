"""Binding lifecycle, topology edits and resolved-shape authoring share one transaction path."""

import numpy as np
import pytest

from anthroforge.application.curve_edit_state import current
from anthroforge.application.workspace_policy import included
from anthroforge.core.entities import Workspace
from tests.graph_fixtures import attach_target
from tests.test_fiber_creation import bind, path, scene
from tests.test_fiber_editing import moved_fiber


def assign(session, fiber, point, target):
    target = attach_target(session, target)
    session.command("construction.curve.binding.set", curve=fiber, point=point, target=target)
    session.wait()
    item = session.document.object(fiber)
    assert item.result.status == "ready", item.result.error
    assert item.edit is None and all(b.attachment for b in item.bindings)
    return item


def test_structural_binding_add_remove_preserves_shape_and_undo(session):
    target, key = moved_fiber(session)
    before, shape = session.document.object(key), path(session, key)
    point = before.points[1].id
    cursor = session.history.cursor
    item = assign(session, key, point, target)
    assert len(item.bindings) == 3 and session.history.cursor == cursor + 1
    np.testing.assert_allclose(path(session, key), shape, atol=1e-12)
    session.command("construction.curve.binding.remove", curve=key, point=point)
    session.wait()
    assert len(session.document.object(key).bindings) == 2
    session.navigate(-1)
    assert session.document.object(key).bindings == item.bindings


def test_mandatory_binding_removal_rejected_without_a_partial_edit(session):
    target, source = scene(session)
    fiber = bind(session, target, source)
    before = session.document
    with pytest.raises(ValueError, match="both endpoint"):
        session.command("construction.curve.binding.remove", curve=fiber.id, point=fiber.points[0].id)
    assert session.document == before


def test_endpoint_extension_and_deletion_transfer_mandatory_binding(session):
    target, key = moved_fiber(session)
    old = session.document.object(key)
    added = session.command(
        "curve.point.insert", curve=key, index=0, point=dict(position=[-0.7, 0.1, 1.7])
    )
    session.wait()
    item = session.document.object(key)
    assert item.result.status == "ready", item.result.error
    assert item.bindings[0].point == added
    assert item.bindings[0].target == old.bindings[0].target
    session.command("curve.point.remove", curve=key, point=added)
    session.wait()
    assert session.document.object(key).bindings == old.bindings


def test_closed_fiber_opening_requires_endpoint_choices(session):
    target, source = scene(session, closed=True)
    fiber = bind(session, target, source)
    with pytest.raises(ValueError, match="both endpoint"):
        session.command("curve.edit", curve=fiber.id, closed=False)
    assign(session, fiber.id, fiber.points[-1].id, target)
    session.command("curve.edit", curve=fiber.id, closed=False)
    session.wait()
    item = session.document.object(fiber.id)
    assert not item.closed and item.result.status == "ready", item.result.error


def test_noop_edit_of_current_shape_does_not_create_history_or_job(session):
    target, key = moved_fiber(session)
    item = current(session, session.document.object(key))
    cursor, jobs, before = session.history.cursor, len(session.scheduler.jobs), session.document
    session.command(
        "curve.point.update", curve=key, point=item.points[1].id, position=item.points[1].position
    )
    assert session.document is before
    assert session.history.cursor == cursor and len(session.scheduler.jobs) == jobs


def pending_project(session, location):
    target, source = scene(session)
    fiber = bind(session, target, source)
    session.command("update_mode", entity=fiber.id, mode="MANUAL")
    point = fiber.points[1].id
    target = attach_target(session, target)
    session.command("construction.curve.binding.set", curve=fiber.id, point=point, target=target)
    session.command("save", path=str(location), blocked_policy="wait")
    session.wait()
    return fiber, point


def test_pending_binding_roundtrip_retains_request_until_manual_evaluation(session, tmp_path):
    location = tmp_path / "pending.anthroforge"
    fiber, point = pending_project(session, location)
    session.command("open", path=str(location))
    session.wait()
    item = session.document.object(fiber.id)
    assert item.edit and any(b.point == point and b.attachment is None for b in item.bindings)
    session.command("curve.evaluate", curve=fiber.id)
    session.wait()
    assert session.document.object(fiber.id).edit is None


def test_guide_bound_fiber_is_associated_with_the_bones_its_landmarks_read(session):
    target, source = scene(session)
    fiber = bind(session, target, source)
    assert all(b.guide and target in b.guide.contributors for b in fiber.bindings)
    focus = Workspace(name="Bone", focused=True, members=(target,))
    assert included(session.document, focus, fiber.id)
