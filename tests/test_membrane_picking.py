"""Exercise guide rays through the production editor, including missed and raised targets."""

import numpy as np
import pytest

from anthroforge.application import membrane_directions
from tests.test_direct_membrane import arrows, draw
from tests.test_point_placement import controller as controller


def input_path(c, key, action, *points):
    tool = c.drawing_tools
    c.refresh()
    c.selection_view.select(key)
    tool.membraneAction(action, {})
    for index, (x, y) in enumerate(points):
        ray = [x, y, 2., 0., 0., -1., 0., 0., 1., .002]
        tool.pointer(ray, [0, 0, -1], index == 0)
    tool.release()
    c.session.wait()


def test_misses_preserve_history(controller):
    s = controller.session
    key = draw(s)
    arrows(s, key)
    before = s.history.cursor
    for action in ("Grab", "Delete", "Reverse", "Delete arrow", "Move node", "Remove branch", "Insert"):
        input_path(controller, key, action, (.55, .38), (.60, .40))
        assert s.history.cursor == before, action


def test_pin_gestures_follow_numbered_handles(controller):
    s = controller.session
    tissue = s.command("tissue.create", source=draw(s))
    s.wait()
    input_path(controller, tissue, "Add pin", (0., .12))
    pin, = s.document.object(tissue).parts[0].a.pins
    assert controller.drawing_tools.membrane.state["tags"][0]["number"] == 1
    input_path(controller, tissue, "Move pin", (0., .12), (.05, .12))
    moved, = s.document.object(tissue).parts[0].a.pins
    assert moved.id == pin.id and moved.hit.position[0] == pytest.approx(.05)
    input_path(controller, tissue, "Remove pin", (.05, .12))
    assert not s.document.object(tissue).parts[0].a.pins


def test_reverse_uses_visible_shaft(controller):
    s = controller.session
    key = draw(s)
    for x1, x2, y in [(-.26, .26, .12), (0, .09, .17)]:
        s.command("membrane.direction", target=key, action="draw", positions=[[x1, y, .55], [x2, y, .55]])
        s.wait()
    sheet = s.document.object(key)
    guide = s.assets[sheet.guide_interior.asset].mesh
    edge, = membrane_directions.edges(guide, sheet.arrows[0])
    length = edge.distances()
    mid = [np.interp(length[-1] / 2, length, x) for x in edge.xyz.T]
    input_path(controller, key, "Reverse", mid[:2])
    assert [a.reversed for a in s.document.object(key).arrows] == [True, False]


@pytest.mark.parametrize("span", [3, 9])
def test_insert_uses_route_even_near_far_end(controller, span):
    s = controller.session
    key = draw(s)
    old = s.document.object(key).loops[0]
    xy = np.asarray([p.hit.position[:2] for p in old])
    click = (xy[span] + 3 * xy[(span + 1) % len(old)]) / 4
    input_path(controller, key, "Insert", click)
    new = s.document.object(key).loops[0]
    assert len(new) == len(old) + 1, controller.message
    assert new[:span + 1] + new[span + 2:] == old
    assert new[span + 1].hit.position[:2] == pytest.approx(click, abs=.002)


def test_rejected_move_marks_conflict(controller):
    s = controller.session
    key = draw(s)
    old = s.document.object(key).loops
    input_path(controller, key, "Grab", (-.145, -.32), (.26, -.10))
    assert s.document.object(key).loops == old
    assert "boundary points" in controller.message, controller.message
    assert any(t["color"] == "danger" for t in controller.drawing_tools.membrane.state["tiles"])


def test_raised_review_and_return(controller):
    s = controller.session
    key = draw(s)
    tissue = s.command("tissue.create", source=key)
    s.wait()
    s.command("membrane.boundary", target=key, action="clearance", clearance_mm=20)
    s.wait()
    graph = dict(positions=[[-.26, .12, .55], [.26, .12, .55]], edges=[[0, 1]])
    s.command("membrane.mcs.preview", target=key, graph=graph)
    s.wait()
    input_path(controller, key, "Arrow", (.26, .12))
    verify_review(controller, tissue, key)


def verify_review(c, tissue, key):
    editor = c.drawing_tools.membrane
    tips = editor.state["handles"]
    assert all(t["point"][2] > .565 for t in tips)
    assert tips[1]["root"] and not tips[0]["root"]
    assert [tag["number"] for tag in editor.state["tags"] if tag["root"]] == [2]
    c.selection_view.select(tissue)
    editor.refresh()
    assert editor.state["review"]["away"]
    assert editor.state["target"] == key and editor.state["review"]["graph"]["root"] == 1
    c.selection_view.select(key)
    editor.refresh()
    assert not editor.state["review"]["away"]
