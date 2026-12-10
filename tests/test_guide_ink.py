from tests.graph_fixtures import add_graph
from tests.test_tissue_interaction import controller as controller


def hidden_scene(controller):
    session = controller.session
    body = add_graph(session)
    curve = session.command("curve.create", name="Guide")
    session.wait()
    session.command("workspace.update", hidden_categories=["curves"])
    controller.refresh()
    return body, curve


def test_only_selected_curve_shows_through_hidden_scene(controller):
    body, curve = hidden_scene(controller)
    controller.selection_view.select(curve)
    ink = controller.viewport_view.guideInk
    assert len(ink["points"]) >= 2 and ink["accepted"]
    assert ink["name"] == controller.session.document.object(curve).name
    controller.selection_view.select(body)
    assert not controller.viewport_view.guideInk
    assert controller.session.workspace.hidden_categories == ("curves",)


def test_hidden_scene_curve_can_enter_and_leave_component_edit(controller):
    _, curve = hidden_scene(controller)
    controller.selection_view.select(curve)
    before = controller.session.document
    editor = controller.authoring
    editor.setEditing(True)
    point = next(row for row in editor.componentRows if row["part"] == "position")
    assert editor.visible and editor.visualLayers["curves"]
    assert editor.curveInteraction.pressComponent(point["key"], False)["key"] == point["key"]
    editor.setEditing(False)
    assert controller.session.document is before
    assert controller.viewport_view.guideInk["points"]
