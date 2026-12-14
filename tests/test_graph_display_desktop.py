"""Graphs in the main viewport, headless (specification_052 §4.2): the tree toggle shows a bone's
graph in world space, a control is picked by ray, and a gizmo drag edits it as one undo step."""

import numpy as np
import pytest
from PySide6.QtCore import QCoreApplication

from anthroforge.application import graph_skin_cache
from anthroforge.desktop import controller_actions as actions
from anthroforge.desktop.controller import Controller
from tests.conftest import wait_for_geometry
from tests.graph_fixtures import graph_path
from tests.test_graph_construction import _end_key, vertices
from tests.test_graph_joints import suppressed
from tests.test_skin_jobs import mock_builder


@pytest.fixture
def controller():
    app = QCoreApplication.instance() or QCoreApplication([])
    controller = Controller()
    controller.timer.stop()
    yield controller
    controller.close()
    assert app


def _bone(controller):
    session = controller.session
    entity = session.command("import", path=str(graph_path("branched")))["entity_id"]
    wait_for_geometry(session, entity)
    session.wait()
    return entity


def _pick_first(display, entity):
    point = display.graphs[entity].points[0]
    origin = point + np.array([0.0, 0.0, 5.0])
    assert display.pick(origin.tolist(), [0.0, 0.0, -1.0], 0.01, True)
    return point


def test_the_tree_toggle_shows_the_graph_where_the_bone_is(controller):
    display, entity = controller.graph_display, _bone(controller)
    controller.run("scp.transform", dict(entity=entity, values=[1, 2, 3, 0, 0, 0, 1, 1, 1]))
    display.toggle(entity)
    assert display.shownIds == [entity]
    graph, session = display.graphs[entity], controller.session
    item = session.document.entity(entity)
    asset = session.assets[item.primitive.source]
    built = graph_skin_cache.built(session.engine, asset, item.construction)
    local = built.arrays["control_points"] + item.geometry_offset
    assert np.allclose(graph.points - (1, 2, 3), local)
    assert np.allclose(graph.linear, np.eye(3)) and display.scene["lines"]
    display.toggle(entity)
    assert display.shownIds == [] and display.scene["lines"] == []


def test_a_picked_control_offers_the_gizmo_and_a_miss_clears_it(controller):
    display, entity = controller.graph_display, _bone(controller)
    display.toggle(entity)
    point = _pick_first(display, entity)
    data = display.transformData
    assert display.active and data["id"] == "graphControl" and not data["readonly"]
    assert np.allclose(data["trs"][:3], point) and len(data["quaternion"]) == 4
    assert not display.pick([50.0, 50.0, 50.0], [0.0, 0.0, -1.0], 0.01, True)
    assert not display.active


def test_a_gizmo_drag_moves_the_control_as_one_undo_step(controller):
    display, session, entity = controller.graph_display, controller.session, _bone(controller)
    display.toggle(entity)
    point = _pick_first(display, entity)
    actions.start_transform(controller, "Move")
    for z in (0.01, 0.02, 0.03):
        actions.transform_delta(controller, [0, 0, z, 0, 0, 0, 1, 1, 1])
    actions.end_transform(controller)
    controls = session.document.entity(entity).construction.controls
    assert len(controls) == 1 and np.allclose(controls[0][1][:3], (0, 0, 0.03))
    controller.refresh()
    assert np.allclose(display.graphs[entity].points[0], point + (0, 0, 0.03))
    controller.run("undo", {})
    assert session.document.entity(entity).construction.controls == ()


def start_node_drag(controller, monkeypatch, mode="LIVE"):
    mock_builder(monkeypatch)
    entity = _bone(controller)
    controller.run("update_mode", dict(entity=entity, mode=mode))
    controller.selection_view.select(entity)
    controller.graph_display.toggle(entity)
    _pick_first(controller.graph_display, entity)
    actions.start_transform(controller, "Move")
    return entity


def test_live_drag_dispatches_before_timer_and_escape_restores_mesh(controller, monkeypatch):
    entity = start_node_drag(controller, monkeypatch)
    session = controller.session
    before = vertices(session, entity)
    actions.transform_delta(controller, [0, 0, .04, 0, 0, 0, 1, 1, 1])
    job = next(j for j in session.scheduler.active_jobs if j.kind == "construction")
    assert job.future is not None and job.execution == "worker"
    session.wait()
    assert not np.allclose(vertices(session, entity), before)
    actions.end_transform(controller, cancel=True)
    session.wait()
    np.testing.assert_allclose(vertices(session, entity), before)
    assert not session.document.entity(entity).construction.controls


@pytest.mark.parametrize("mode", ["ON_RELEASE", "MANUAL"])
def test_deferred_modes_do_not_rebuild_during_drag(controller, monkeypatch, mode):
    entity = start_node_drag(controller, monkeypatch, mode)
    session = controller.session
    before = vertices(session, entity)
    state = controller.skin_panel.state
    revision = state["contributor"]["revision"]
    actions.transform_delta(controller, [0, 0, .04, 0, 0, 0, 1, 1, 1])
    session.wait()
    np.testing.assert_allclose(vertices(session, entity), before)
    assert state["contributor"]["revision"] == revision
    actions.end_transform(controller)
    session.wait()
    assert state["contributor"]["revision"] != revision
    assert np.allclose(vertices(session, entity), before) == (mode == "MANUAL")


def test_a_held_bone_shows_its_graph_read_only(controller):
    display, session, entity = controller.graph_display, controller.session, _bone(controller)
    display.toggle(entity)
    _pick_first(display, entity)
    session.graph_holds.add(entity)
    assert display.transformData["readonly"]


def test_gizmo_totals_turn_into_the_bones_own_frame():
    from anthroforge.desktop.graph_display import local_amount

    quarter = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]) * 2.0
    move = local_amount("Move", [2, 0, 0, 0, 0, 0, 1, 1, 1], quarter)
    assert np.allclose(quarter @ move, (2, 0, 0)) and np.allclose(move, (0, -1, 0))
    turn = local_amount("Rotate", [0, 0, 0, 90, 0, 0, 1, 1, 1], quarter)
    assert np.allclose(turn, (0, -np.pi / 2, 0))
    assert np.allclose(local_amount("Scale", [0, 0, 0, 0, 0, 0, 2, 2, 2], quarter), (2, 1, 1))


def _jointed_pair(controller):
    session, parent = controller.session, _bone(controller)
    child = session.command("import", path=str(graph_path("capsule")), parent=parent)
    wait_for_geometry(session, child["entity_id"])
    session.wait()
    return parent, child["entity_id"]


def test_the_eyedropper_shows_both_graphs_picks_a_parent_node_and_restores(controller):
    session, display, picker = controller.session, controller.graph_display, controller.graph_picker
    parent, child = _jointed_pair(controller)
    automatic = session.document.entity(child).joint
    picker.start(parent, "joint.pick", {"entity": child}, "parent", [parent, child])
    assert picker.active and set(display.shownIds) == {parent, child}
    keys = display.graphs[parent].keys
    index = next(i for i, k in enumerate(keys) if k != automatic.parent)
    point = display.graphs[parent].points[index]
    assert display.pick((point + (0.0, 0.0, 5.0)).tolist(), [0.0, 0.0, -1.0], 0.01, True)
    session.wait()
    assert not picker.active and display.shownIds == []
    joint = session.document.entity(child).joint
    assert joint.manual and joint.parent == keys[index] and joint.child == automatic.child


def test_escape_cancels_the_eyedropper_without_picking(controller):
    display, picker = controller.graph_display, controller.graph_picker
    parent = _bone(controller)
    display.toggle(parent)
    picker.start(parent, "joint.pick", {"entity": parent}, "parent", [parent])
    picker.cancel()
    assert not picker.active and display.shownIds == [parent]
    assert not picker.offer((parent, "k1"))


def test_a_hooked_control_is_shown_and_picked_where_the_hook_put_it(controller):
    """Codex review: the viewport reads the hooked construction, like skinning and joints."""
    display, entity = controller.graph_display, _bone(controller)
    session = controller.session
    key = session.document.entity(entity).construction.keys[0].text()
    hook = session.command("hook.create", elements=[dict(kind="GRAPH", target=entity, part=key)])
    centre = np.reshape(session.document.control(hook).matrix, (4, 4))[:3, 3]
    values = [*(centre + (0.0, 0.0, 0.5)).tolist(), 0, 0, 0, 1, 1, 1]
    session.command("control.transform", control=hook, values=values)
    session.wait()
    display.toggle(entity)
    np.testing.assert_allclose(display.graphs[entity].points[0], centre + (0.0, 0.0, 0.5))
    _pick_first(display, entity)
    assert display.selected == (entity, key)


def test_the_selection_clears_when_an_edit_removes_its_control(controller):
    """Codex review: suppressing a branch removes its end control, which was selected."""
    display, entity = controller.graph_display, _bone(controller)
    display.toggle(entity)
    gone = _end_key(controller.session, entity)
    display.selected = (entity, gone.text())
    suppressed(controller.session, entity, gone)
    display.synchronize(force=True)
    assert display.selected is None and display.scene["lines"]
