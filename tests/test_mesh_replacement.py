"""Revision-checked source replacement preserves identity and exposes destructive changes.

Since 0.5.2 a graph SCP's source is replaced by another graph SCP file (stage D part 3): the
box fixture again keeps the topology, the capsule fixture changes it."""

import numpy as np
import pytest

from tests.graph_fixtures import add_graph, graph_path

SAME, CHANGED = graph_path("box"), graph_path("capsule")


def source(session):
    # Some review and measurement tests take a whole-document snapshot after setup.
    return add_graph(session, "box")


def assessment(session, target, path):
    result = session.command("scp.mesh.replace.assess", target=target, path=str(path))
    session.wait(10)
    state = session.command("scp.mesh.replace.status")
    assert state["state"] == "ready", state
    return result["token"], state


def test_same_mesh_replacement_keeps_identity_and_one_undo(session):
    target = source(session)
    before, cursor = session.document.entity(target), session.history.cursor
    token, state = assessment(session, target, SAME)
    assert session.document.entity(target) == before and session.history.cursor == cursor
    assert state["matching_topology"] and not state["changes"]
    session.command("scp.mesh.replace.apply", token=token)
    session.wait(10)
    after = session.document.entity(target)
    assert after.result.status == "ready", after.result.error
    assert after.id == before.id and after.matrix == before.matrix
    assert after.primitive.source != before.primitive.source
    assert session.history.cursor == cursor + 1
    session.command("undo")
    assert session.document.entity(target).primitive == before.primitive


def mirrored_scene(session):
    root = session.command("scp.empty", name="Root")
    target = add_graph(session, "box", parent=root)
    session.command("mirror.configure", target=root, enabled=True)
    return root, target


def test_mesh_review_survives_publication_of_a_downstream_guide(session, monkeypatch):
    from tests.test_skin_jobs import mock_builder

    mock_builder(monkeypatch)
    target = source(session)
    token, _ = assessment(session, target, SAME)
    before = session.document.skin_stage("scp_guide").revision
    session.command("guide.checkpoint.build",
        checkpoint=session.document.guiding_surface.layers[0].id)
    session.wait()
    assert session.document.skin_stage("scp_guide").revision > before
    assert session.command("scp.mesh.replace.status")["state"] == "ready"
    session.command("scp.mesh.replace.apply", token=token)
    session.wait()
    assert session.document.entity(target).result.status == "ready"


def test_mirror_aliases_are_valid_review_inputs_and_plane_changes_stale_the_review(session):
    root, target = mirrored_scene(session)
    token, state = assessment(session, target, SAME)
    assert state["matching_topology"]
    session.command("mirror.configure", target=root, shift=0.2)
    assert session.command("scp.mesh.replace.status")["state"] == "stale"
    with pytest.raises(ValueError, match="current successful"):
        session.command("scp.mesh.replace.apply", token=token)
    token, _ = assessment(session, target, SAME)
    session.command("scp.mesh.replace.apply", token=token)
    session.wait()
    assert session.document.entity(target).result.status == "ready"


def test_changed_source_keeps_an_origin_child_without_review(session):
    """A child follows its parent's origin (0.5.2), so a new topology breaks nothing under it."""
    target = source(session)
    child = add_graph(session, "small_box", parent=target)
    child_matrix = session.document.entity(child).matrix
    token, state = assessment(session, target, CHANGED)
    assert not state["matching_topology"] and not state["changes"]
    apply_review(session, token, state)
    assert session.document.entity(child).status == "ready"
    np.testing.assert_allclose(session.document.entity(child).matrix, child_matrix, atol=1e-12)


def apply_review(session, token, state):
    session.command(
        "scp.mesh.replace.apply", token=token, approved=[c["key"] for c in state["changes"]]
    )
    session.wait(10)


def test_stale_mesh_review_rejects_atomically(session):
    target = source(session)
    token, _ = assessment(session, target, SAME)
    session.command("scp.transform", entity=target, values=[1, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait(5)
    before = session.document
    with pytest.raises(ValueError, match="current successful"):
        session.command("scp.mesh.replace.apply", token=token)
    assert session.document == before


def test_fiber_replacement_retains_pin_targets_and_accepted_shape(session, dense_box_guide):
    from tests.test_fiber_creation import bind
    from tests.test_surface_workflow import curve

    target = source(session)
    fiber = bind(session, session.document.guiding_surface.active, curve(session, 0))
    original = session.resources.paths[fiber.result.asset].path.array().copy()
    token, state = assessment(session, target, CHANGED)
    apply_review(session, token, state)
    current = session.document.object(fiber.id)
    assert current.result.status == "ready", current.result.error
    assert [b.reference for b in current.bindings] == [b.reference for b in fiber.bindings]
    actual = session.resources.paths[current.result.asset].path.array()
    np.testing.assert_allclose(actual[:, :3], original[:, :3], atol=1e-8)


def test_rename_and_new_relationships_invalidate_reviews(session):
    target = source(session)
    token, _ = assessment(session, target, SAME)
    session.command("scp.rename", entity=target, name="Renamed")
    assert session.command("scp.mesh.replace.status")["state"] == "stale"
    with pytest.raises(ValueError, match="definitions changed"):
        session.command("scp.mesh.replace.apply", token=token)
    token, _ = assessment(session, target, SAME)
    session.command("scp.empty", parent=target, name="New child")
    assert session.command("scp.mesh.replace.status")["state"] == "stale"
    with pytest.raises(ValueError, match="relationships changed|membership changed"):
        session.command("scp.mesh.replace.apply", token=token)


def test_nonroot_replacement_preserves_pose_without_review(session):
    parent = source(session)
    target = add_graph(session, "small_box", parent=parent)
    before = session.document.entity(target).matrix
    token, state = assessment(session, target, CHANGED)
    assert not state["changes"]
    apply_review(session, token, state)
    np.testing.assert_allclose(session.document.entity(target).matrix, before, atol=1e-12)


def test_failed_assessment_and_cancel_leave_no_authored_change(session, tmp_path):
    target = source(session)
    before, cursor = session.document, session.history.cursor
    broken = tmp_path / "broken.afgraph"
    broken.write_text("not a graph SCP")
    session.command("scp.mesh.replace.assess", target=target, path=str(broken))
    session.wait(5)
    assert session.command("scp.mesh.replace.status")["state"] == "failed"
    assert session.document == before and session.history.cursor == cursor
    assessment(session, target, SAME)
    session.command("scp.mesh.replace.cancel")
    assert session.command("scp.mesh.replace.status")["state"] == "idle"
    assert session.document == before and session.history.cursor == cursor


def test_matching_replacement_keeps_children_valid_after_reopen(session, tmp_path):
    target = source(session)
    child = add_graph(session, "small_box", parent=target)
    token, state = assessment(session, target, SAME)
    assert state["matching_topology"] and not state["changes"]
    session.command("scp.mesh.replace.apply", token=token)
    session.wait(10)
    path = tmp_path / "replaced.anthroforge"
    session.command("save", path=str(path), blocked_policy="wait")
    session.command("open", path=str(path))
    session.wait()
    assert session.document.entity(child).status == "ready"
