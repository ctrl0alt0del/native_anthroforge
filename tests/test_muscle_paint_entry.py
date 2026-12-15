"""Exercise Muscle Paint entry with a waiting, building or unavailable layer."""

from dataclasses import replace

import pytest

from tests.test_point_placement import controller as controller
from tests.test_skin_jobs import imported, mock_builder


@pytest.fixture
def waiting(controller, monkeypatch):
    session = controller.session
    key = imported(session, monkeypatch)
    session.command("update_mode", mode="MANUAL")
    session.replace_document(skin=replace(session.document.skin, update_mode="FINAL"))
    session.command("scp.transform", entity=key, values=[.02, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait()
    controller.refresh()
    layer = session.command("guide.inspect")["checkpoints"][0]
    assert layer["state"] == "waiting" and layer["asset"]
    return controller.drawing_tools


def finish(tool):
    tool.controller.session.wait()
    tool.controller.refresh()
    assert not tool.state["muscle_entry"]["pending"]


def test_missing_skeleton_explains_why_no_draft_was_started(controller):
    tool = controller.drawing_tools
    tool.begin("MUSCLE_PAINT")
    assert "SCP" in tool.state["muscle_entry"]["error"]
    assert not tool.mode and not controller.session.muscle_paint.drafts


def test_waiting_click_starts_one_build_and_opens_brush(waiting):
    session = waiting.controller.session
    before = session.document.guiding_surface.drawing.stage
    waiting.begin("MUSCLE_PAINT")
    assert waiting.state["muscle_entry"]["pending"]
    assert not waiting.mode and not session.muscle_paint.drafts
    finish(waiting)
    after = session.document.guiding_surface.drawing.stage
    assert after.revision == before.revision + 1
    assert waiting.mode == "MUSCLE_PAINT"
    assert session.muscle_paint.current().asset == after.asset


def test_reuse_running_build_and_keep_it_when_opening_is_cancelled(waiting):
    session = waiting.controller.session
    job = session.command("guide.checkpoint.build",
        checkpoint=session.document.guiding_surface.layers[0].id)
    waiting.begin("MUSCLE_PAINT")
    assert [j.id for j in session.skin_pipeline.active()] == [job]
    waiting.dismissPaintEntry()
    finish(waiting)
    assert session.scheduler.registry.by_id[job].state == "succeeded"
    assert not waiting.mode and not session.muscle_paint.drafts


def test_different_tool_prevents_late_open(waiting):
    waiting.begin("MUSCLE_PAINT")
    waiting.begin("POINTS")
    finish(waiting)
    assert waiting.mode == "POINTS"
    assert not waiting.controller.session.muscle_paint.drafts


def test_failed_build_reports_failure_then_allows_retry(waiting, monkeypatch):
    def fail(_request):
        raise ValueError("Guide build rejected")

    mock_builder(monkeypatch, build=fail)
    waiting.begin("MUSCLE_PAINT")
    finish(waiting)
    assert not waiting.mode and not waiting.controller.session.muscle_paint.drafts
    assert "Guide build rejected" in waiting.state["muscle_entry"]["error"]
    mock_builder(monkeypatch)
    waiting.begin("MUSCLE_PAINT")
    finish(waiting)
    assert waiting.mode == "MUSCLE_PAINT"
