"""Contextual skin controls follow selection without changing the inspected document."""

from tests.test_quick_fiber import cube
from tests.test_quick_fiber_interaction import controller as controller


def test_skin_source_panel_tracks_selection_and_shared_commands(controller):
    target = cube(controller.session)
    before = controller.session.document
    controller.refresh()
    controller.selection_view.select(target)
    controller.refresh()
    state = controller.skin_panel.state["contributor"]
    assert state["owner"] == target and state["scp"] and state["editable"]
    assert controller.session.document is before
    values = dict(density_mode="SUBTREE_BUDGET", target_quads=1000)
    controller.run("skin.contributor.configure", dict(owner=target, values=values))
    assert controller.skin_panel.state["contributor"]["settings"]["target_quads"] == 1000
    controller.run("undo", {})
    assert controller.skin_panel.state["contributor"]["settings"]["density_mode"] == "INHERIT"
