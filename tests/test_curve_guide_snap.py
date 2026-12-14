"""A displayed guide competes with anatomy for the nearest curve placement hit."""

import numpy as np
import pytest

from anthroforge.core import guide_support
from anthroforge.core.entities import IDENTITY
from tests.graph_fixtures import surface_point
from tests.test_branch_placement import displayed
from tests.test_point_placement import check_undo_redo, click
from tests.test_point_placement import controller as controller
from tests.test_skin_jobs import imported
from tests.test_strokes import pointer


def present(controller):
    controller.refresh()
    for _ in range(4):
        for model in controller.geometry_models():
            model.drain()
        controller.frame_presented()


@pytest.fixture
def guided(controller, monkeypatch):
    session = controller.session
    bone = imported(session, monkeypatch)
    session.command("workspace.update", show_scp_guide=True)
    present(controller)
    stage = session.document.guiding_surface.drawing.stage
    mesh = session.assets[stage.asset].mesh
    assert mesh.handle in [row["handle"] for row in controller.render_model.active_rows()]
    return controller, bone, mesh


def guide_point(session, mesh, x):
    return session.engine.pick(mesh, IDENTITY, [x, 0, 3], [0, 0, -1])[4:7]


@pytest.mark.parametrize(("depth", "ctrl"), [("SURFACE", True), ("SURFACE", False), ("VIEW", True)])
def test_guide_preview_draft_finish_and_undo(guided, depth, ctrl):
    controller, bone, mesh = guided
    tool, session = controller.drawing_tools, controller.session
    expected = [guide_point(session, mesh, x) for x in (0, 0.25)]
    assert expected[0][2] > surface_point(session, bone, 0, 0)[2] + 0.001
    tool.begin("POINTS")
    tool.setting("depth", depth)
    tool.setSnapping(ctrl)
    tool.pointer(pointer(), [0, 0, -1], False)
    np.testing.assert_allclose(tool.hover, expected[0], atol=1e-6)
    click(tool, 0)
    click(tool, 0.25)
    np.testing.assert_allclose(tool.stroke.read()[:, :3], expected, atol=1e-6)
    confirm_curve(controller, expected)


def confirm_curve(controller, expected):
    session = controller.session
    before = session.history.cursor
    assert controller.drawing_tools.finishDraft(), controller.message
    jobs = session.scheduler.registry.by_id.values()
    snap = next(job for job in jobs if job.kind == "surface_snap")
    assert guide_support.port(session.document, "root") in snap.observes
    session.wait()
    assert snap.state == "succeeded", snap.error
    assert not session.scheduler.errors
    actual = [point.position for point in session.document.objects[-1].points]
    np.testing.assert_allclose(actual, expected, atol=1e-6)
    assert session.history.cursor == before + 1
    check_undo_redo(session)


@pytest.mark.parametrize("selected_only", [False, True])
def test_hidden_or_unselected_guide_leaves_bone_available(guided, selected_only):
    controller, bone, _ = guided
    session, tool = controller.session, controller.drawing_tools
    session.command("workspace.update", show_scp_guide=selected_only)
    present(controller)
    controller.selection_view.select(bone)
    tool.begin("POINTS")
    tool.setting("depth", "SURFACE")
    tool.setting("selected_only", selected_only)
    tool.setSnapping(True)
    click(tool, 0)
    np.testing.assert_allclose(tool.hover, surface_point(session, bone, 0, 0), atol=1e-6)


def test_ctrl_with_guide_as_only_surface_and_release_to_view_plane(guided):
    controller, bone, mesh = guided
    session, tool = controller.session, controller.drawing_tools
    session.command("workspace.update", hidden=[bone])
    present(controller)
    tool.begin("POINTS")
    tool.setSnapping(True)
    click(tool, 0)
    tool.setSnapping(False)
    click(tool, 0.25)
    confirm_curve(controller, [guide_point(session, mesh, 0), [0.25, 0, 0]])


def test_branch_keeps_junction_and_snaps_next_point(guided):
    controller, _, mesh = guided
    session, tool = controller.session, controller.drawing_tools
    displayed(controller)
    tool.begin("BRANCH")
    tool.setting("depth", "SURFACE")
    tool.setSnapping(True)
    click(tool, 0, 1)
    click(tool, 0.25)
    assert tool.finishDraft(), controller.message
    session.wait()
    first, last = session.document.objects[-1].points
    assert first.junction and first.position == (0, 1, 0)
    np.testing.assert_allclose(last.position, guide_point(session, mesh, 0.25), atol=1e-6)


def test_freehand_surface_offset_uses_visible_guide(guided):
    controller, _, mesh = guided
    session, tool = controller.session, controller.drawing_tools
    tool.begin("DRAW")
    tool.setting("depth", "SURFACE")
    tool.setting("method", "POLYLINE")
    tool.setting("offset", 0.01)
    tool.pointer(pointer(), [0, 0, -1], True)
    tool.pointer(pointer(0.25), [0, 0, -1], False)
    tool.release()
    session.wait()
    points = session.document.objects[-1].points
    for point, x in zip(points, (0, 0.25), strict=True):
        delta = np.asarray(point.position) - guide_point(session, mesh, x)
        assert np.linalg.norm(delta) == pytest.approx(0.01, abs=1e-6)
