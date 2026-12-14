"""The guide preview is a viewport choice, independent of skeleton evaluation."""

from dataclasses import replace
from unittest.mock import patch

import pytest
from PySide6.QtCore import QCoreApplication

from anthroforge.application import attachment_ends
from anthroforge.core.guiding_surface import GuideLayer
from anthroforge.desktop import scene_state, skin_scene
from anthroforge.desktop.controller import Controller
from tests.graph_fixtures import add_graph
from tests.test_skin_jobs import imported, mock_builder
from tests.test_skin_pipeline_repair import ready_final


@pytest.fixture
def skeleton(monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    controller = Controller()
    controller.timer.stop()
    mock_builder(monkeypatch)
    try:
        parent = add_graph(controller.session, "box")
        child = add_graph(controller.session, "capsule", parent=parent)
        yield controller, child
    finally:
        controller.close()
    assert app


def test_only_selected_bone_requests_joint_markers(skeleton):
    controller, child = skeleton
    session = controller.session
    expected = attachment_ends.ends(session, session.document.entity(child))
    with patch.object(attachment_ends, "ends", wraps=attachment_ends.ends) as ends:
        controller.refresh()
        ends.assert_not_called()
        controller.selection_view.select(child)
        assert controller.authoring.transformData["anchors"] == expected
        controller.run("workspace.update", {"anchors": False})
        assert controller.authoring.transformData["anchors"] == []
        controller.run("workspace.update", {"anchors": True})
        assert controller.authoring.transformData["anchors"] == expected


def test_skin_display_changes_reuse_skeleton_records(skeleton):
    controller, _ = skeleton
    controller.refresh()
    with patch.object(scene_state, "record", wraps=scene_state.record) as record:
        controller.run("workspace.update", {"show_scp_guide": True})
        controller.run("workspace.update", {"show_vcp_guide": False})
        controller.run("workspace.update", {"skin_display": "NONE"})
        record.assert_not_called()
        controller.run("workspace.update", {"hidden_categories": ["geometry"]})
        assert record.called


def test_shared_drawing_layer_has_one_visible_surface_and_one_switch(skeleton):
    controller, _ = skeleton
    controller.refresh()
    guide = controller.session.document.guiding_surface.drawing.stage
    assert not controller.skin_panel.state["showDrawingLayer"]
    assert not list(skin_scene.stages(controller.session))
    for flag in (True, False, True, False):
        controller.run("workspace.update", {"show_scp_guide": flag})
        assert controller.skin_panel.state["showDrawingLayer"] is flag
        assets = [row["asset"] for row in controller._render_rows]
        assert assets.count(guide.asset) == int(flag)
    assert list(skin_scene.stages(controller.session, True)) == [("scp_guide", guide)]
    assert not list(skin_scene.stages(controller.session))


@pytest.mark.parametrize("shown", [True, False])
def test_shared_draft_respects_saved_guide(session, monkeypatch, tmp_path, shown):
    imported(session, monkeypatch)
    session.command("workspace.update", show_scp_guide=shown)
    path = str(tmp_path / "guide.anthroforgex")
    session.command("save", path=path, blocked_policy="wait")
    session.command("open", path=path)
    session.wait()
    assert session.workspace.skin_display == "AUTO"
    assert session.document.guiding_surface.drawing.stage.asset in session.assets
    assert bool(list(skin_scene.stages(session))) is shown


def test_explicit_draft_has_the_same_eye_as_the_drawing_layer(session, monkeypatch):
    imported(session, monkeypatch)
    session.command("workspace.update", skin_display="ENVELOPE")
    assert skin_scene.visible(session, "scp_guide")
    assert skin_scene.displayed(session) == session.document.guiding_surface.drawing.stage
    session.command("workspace.update", show_scp_guide=False)
    assert not list(skin_scene.stages(session))


def test_shared_guide_honors_legacy_draft_flag_until_eye_is_set(session, monkeypatch):
    imported(session, monkeypatch)
    session.command("workspace.update", show_vcp_guide=True)
    assert skin_scene.visible(session, "scp_guide")
    assert len(list(skin_scene.stages(session))) == 1
    session.command("workspace.update", show_scp_guide=False)
    assert not list(skin_scene.stages(session))


def test_distinct_outer_layer_and_final_remain_independent(session, monkeypatch):
    ready_final(session, monkeypatch)
    final = session.document.skin.final
    session.command("workspace.update", show_scp_guide=False)
    assert list(skin_scene.stages(session)) == [("final", final)]
    guide = session.document.guiding_surface
    outer = GuideLayer("outer", session.document.skin.topology)
    session.replace_document(guiding_surface=replace(guide, layers=(*guide.layers, outer)))
    session.command("workspace.update", skin_display="ENVELOPE")
    assert list(skin_scene.stages(session)) == [("envelope", outer.stage)]
    session.command("workspace.update", show_scp_guide=True)
    assert [s for _, s in skin_scene.stages(session)] == [outer.stage, guide.drawing.stage]
