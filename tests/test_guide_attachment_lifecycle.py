"""Construction and ordinary value edits have distinct coordinated guide operations."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import guide_attachment_audit, guide_layers
from tests.graph_fixtures import add_graph
from tests.test_skin_automatic_pipeline import hold_draft
from tests.test_skin_jobs import captured_draft, mock_builder


def captured_shell(request):
    output = captured_draft(request)
    mesh = output.mesh
    expanded = request.engine.create_mesh(mesh.array(0) * 3, mesh.array(1), mesh.array(2))
    return replace(output, mesh=expanded)


def built(session, monkeypatch):
    calls = []

    def build(request):
        calls.append(request.document.revision)
        return captured_shell(request)

    mock_builder(monkeypatch, build)
    root = add_graph(session, "box")
    session.wait()
    assert guide_layers.current(session.document, session.resources, "root")
    return root, calls


def stage(session):
    return session.document.guiding_surface.layers[0].stage


def submit_move(session, root, amount):
    x, y, z = session.document.entity(root).matrix[3:12:4]
    session.command("scp.transform", entity=root, values=[x + amount, y, z, 0, 0, 0, 1, 1, 1])


def move(session, root, amount):
    submit_move(session, root, amount)
    session.wait()


def test_value_edit_transport_and_history(session, monkeypatch):
    root, calls = built(session, monkeypatch)
    previous = stage(session)
    original = session.assets[previous.asset].mesh.array(0).copy()
    move(session, root, 0.2)
    assert len(calls) == 1 and stage(session).attachment == previous.attachment
    assert guide_layers.current(session.document, session.resources, "root")
    assert_coordinates(session, original + [0.2, 0, 0])
    session.command("undo")
    session.wait()
    assert stage(session) == previous
    session.command("redo")
    session.wait()
    assert stage(session).attachment == previous.attachment and len(calls) == 1


def assert_coordinates(session, expected):
    np.testing.assert_allclose(session.assets[stage(session).asset].mesh.array(0), expected)


def test_tree_change_waits_for_explicit_full_rebuild(session, monkeypatch):
    root, calls = built(session, monkeypatch)
    previous = stage(session)
    add_graph(session, "small_box", parent=root)
    session.wait()
    assert len(calls) == 1 and stage(session) == previous
    assert "Full rebuild" in session.skin_pipeline.reason
    session.command("guide.checkpoint.build", checkpoint="root")
    session.wait()
    assert len(calls) == 2
    assert guide_layers.current(session.document, session.resources, "root")
    assert stage(session).attachment != previous.attachment


def test_failed_transport_retains_accepted_stage_and_exposes_failure(session, monkeypatch):
    root, calls = built(session, monkeypatch)
    previous = stage(session)

    def reject(request, shell):
        raise ValueError("Qualification audit rejected candidate")

    monkeypatch.setattr(guide_attachment_audit, "run", reject)
    move(session, root, 0.2)
    assert stage(session) == previous and len(calls) == 1
    assert not guide_layers.current(session.document, session.resources, "root")
    jobs = [j for j in session.scheduler.jobs if j.kind == "skin_scp_guide"]
    assert jobs[-1].state == "failed" and "Qualification audit" in jobs[-1].error


def test_undo_failed_edit_retires_its_collision_status(session, monkeypatch):
    root, _ = built(session, monkeypatch)
    previous = stage(session)

    def reject(request, shell):
        raise ValueError("Bone overlap at rejected endpoint")

    with monkeypatch.context() as patch:
        patch.setattr(guide_attachment_audit, "run", reject)
        move(session, root, 0.2)
    assert "Bone overlap" in session.skin_pipeline.reason
    session.command("undo")
    session.wait()
    assert stage(session) == previous and not session.skin_pipeline.failed_stage
    assert "Bone overlap" not in session.skin_pipeline.reason


def wait_for_transport(session, ready):
    for _ in range(100):
        session.scheduler.tick()
        if ready.wait(0.05):
            return session.skin_pipeline.active()[0]
    pytest.fail("The first guide transport never reached publication")


@pytest.mark.parametrize("reject", [True, False])
def test_superseded_transport_cannot_publish_contacts_or_failure(session, monkeypatch, reject):
    root, _ = built(session, monkeypatch)
    original = session.assets[stage(session).asset].mesh.array(0).copy()
    ready, release = hold_draft(monkeypatch, reject)
    submit_move(session, root, 0.2)
    try:
        first = wait_for_transport(session, ready)
        submit_move(session, root, 0.2)
    finally:
        release.set()
    session.wait()
    assert first.state == "obsolete" and not session.skin_pipeline.failed_stage
    assert "Superseded" not in session.skin_pipeline.reason
    assert_coordinates(session, original + [0.4, 0, 0])
