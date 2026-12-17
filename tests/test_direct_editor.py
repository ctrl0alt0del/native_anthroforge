"""Exercise the actual desktop input adapter with a coarse guide."""

from tests.test_direct_membrane import draw, guide, outline
from tests.test_point_placement import controller as controller


def test_editor(controller):
    session, tool = controller.session, controller.drawing_tools
    key = draw(session)
    controller.refresh()
    controller.selection_view.select(key)
    tool.membraneAction("Grab", {})
    assert tool.mode == "MEMBRANE_EDIT" and tool.state["membrane"]["handles"]
    tool.pointer([-.145, -.32, 2., 0., 0., -1., 0., 0., 1.], [0, 0, -1], True)
    tool.pointer([-.145, -.39, 2., 0., 0., -1., 0., 0., 1.], [0, 0, -1], False)
    tool.release()
    session.wait()
    assert session.document.object(key).loops[0][3].hit.position[1] < -.37, controller.message


def test_brush_retires_hidden_side(controller):
    session, tool = controller.session, controller.drawing_tools
    key = draw(session)
    target = session.command("tissue.create", source=key)
    session.command("tissue.configure", target=target, changes=dict(both_sides=True))
    session.wait()
    controller.refresh()
    controller.selection_view.select(target)
    tool.membraneAction("Thickness", {"side": "b"})
    assert tool.state["membrane"]["side"] == "b"
    session.command("tissue.configure", target=target, changes=dict(both_sides=False))
    controller.refresh()
    assert tool.state["membrane"]["side"] == "a"


def test_point_creation(controller):
    session, tool = controller.session, controller.drawing_tools
    guide(session)
    controller.refresh()
    tool.begin("GUIDE_PAINT")
    for x, y, _ in outline() + [outline()[0]]:
        tool.pointer([x, y, 2., 0., 0., -1., 0., 0., 1.], [0, 0, -1], True)
        tool.release()
    assert tool.guide.boundary_ready, controller.message
    tool.pickGuideInterior()
    tool.pointer([.01, .1, 2., 0., 0., -1., 0., 0., 1.], [0, 0, -1], True)
    session.wait()
    tool.synchronize()
    tool.finish()
    assert len(session.document.objects) == 1, controller.message
