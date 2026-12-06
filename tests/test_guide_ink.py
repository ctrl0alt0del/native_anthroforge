from tests.test_tissue_interaction import controller as controller


def test_selected_body_keeps_its_guide_when_scene_curves_are_off(controller):
    session = controller.session
    body = session.command("primitive.create", kind="BODY")
    session.wait()
    session.command("workspace.update", hidden_categories=["curves"])
    controller.refresh()
    controller.selection_view.select(body)
    ink = controller.viewport_view.guideInk
    assert len(ink) == 1 and ink[0]["focused"] and len(ink[0]["points"]) >= 2
    assert session.workspace.hidden_categories == ("curves",)
    guide = session.document.entity(body).primitive.curves[0].curve
    controller.run("view.hide", {"targets": [guide]})
    assert not controller.viewport_view.guideInk
