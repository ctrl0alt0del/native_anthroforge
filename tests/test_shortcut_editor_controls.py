"""Shortcut field transport, controlling-driver navigation and scoped policy editing."""

import pytest

from tests.test_driving_formulas import curve, driver, reference
from tests.test_shortcut_copy import hierarchy
from tests.test_tissue_interaction import controller as controller


def policy_editor(controller):
    root, child = hierarchy(controller.session)
    ref = reference(root, ("transform", "rotation"), 2)
    key = controller.session.command("shortcut.expose", reference=ref)
    panel = controller.shortcut_panel
    panel.configure(True, True, "")
    panel.editor.select(key)
    return panel.editor.policy_editor, root, child, ref


def test_policy_editor_search_and_configuration_do_not_move_anatomy(controller):
    editor, root, child, ref = policy_editor(controller)
    before = controller.session.document.entities
    assert editor.ownerName == "Root"
    editor.filter("child")
    assert [row["target"] for row in editor.rows.rows] == [child]
    editor.override(child, "follow_rotation", "DISABLED")
    state = controller.session.command("shortcut.inspect", reference=ref)
    assert state["policy"]["descendants"][0]["follow_rotation"] == "DISABLED"
    assert controller.session.document.entities == before
    editor.override(child, "follow_rotation", "KEEP")
    assert (
        controller.session.command("shortcut.inspect", reference=ref)["policy"]["descendants"] == ()
    )


def test_policy_editor_rejects_override_outside_owner_descendants(controller):
    editor, root, _, ref = policy_editor(controller)
    editor.override(root, "follow_rotation", "DISABLED")
    assert (
        controller.session.command("shortcut.inspect", reference=ref)["policy"]["descendants"] == ()
    )
    assert "descendants" in controller.message


@pytest.mark.parametrize("kind", ["PROPERTY", "DRIVER"])
def test_integer_controls_accept_integral_qml_numbers_without_truncating(controller, kind):
    session, panel = controller.session, controller.shortcut_panel
    target = curve(session)
    ref = reference(target)
    key = session.command("shortcut.expose", reference=ref)
    if kind == "DRIVER":
        key, _ = driver(session, target, "value", kind="INTEGER", value=8)
    panel.editValue(key, -1, 11.0, False)
    session.wait(5)
    assert session.document.object(target).resolution == 11
    panel.editValue(key, -1, 11.5, False)
    session.wait(5)
    assert session.document.object(target).resolution == 11
    assert "Integer" in controller.message


def test_driven_field_navigation_opens_hidden_controlling_driver(controller):
    session, panel = controller.session, controller.shortcut_panel
    target = curve(session)
    ref = reference(target)
    key, formula = driver(session, target, "8")
    session.command("driver.configure", driver=key, changes=dict(label="Detail", exposed=False))
    session.wait(5)
    state = panel.propertyState(ref, session.document.revision)
    assert not state["writable"] and state["driver"] == key and state["formula"] == formula
    requested = []
    panel.revealRequested.connect(lambda: requested.append(True))
    panel.openDriver(ref)
    assert panel.editor.key == key and requested == [True]
    assert session.document.driving_shortcuts[0].exposed is False


def upper_ribs(session):
    key = session.command("scp.empty", name="Upper ribs")
    component = reference(key, ("transform", "scale"), 0)
    return key, component


def test_property_driver_preserves_axis_value_until_edit_and_undoes_as_one_step(controller):
    session = controller.session
    _, scale_x = upper_ribs(session)
    before = session.command("property.get", reference=scale_x)["value"]
    key = session.command("driver.create_from_property", reference=scale_x, label="Shoulder width")
    assert session.command("driver.inspect", driver=key)["value"] == before == 1
    assert session.command("property.get", reference=scale_x)["value"] == before
    session.command("undo")
    assert not session.document.driving_shortcuts
    assert session.command("property.get", reference=scale_x)["value"] == 1


def test_target_picker_matches_display_label_and_keeps_axis_identity(controller):
    session, editor = controller.session, controller.shortcut_panel.editor
    key, scale_x = upper_ribs(session)
    editor.discover("UPPER RIBS / Transform scale · X", "TARGET")
    row, = editor.targets.rows
    assert row["reference"] == scale_x
    editor.discover("Upper ribs Scale Y", "TARGET")
    row, = editor.targets.rows
    assert row["reference"] == reference(key, ("transform", "scale"), 1)


def test_linked_target_requires_review_of_current_value(controller):
    session = controller.session
    key, scale_x = upper_ribs(session)
    scale_y = reference(key, ("transform", "scale"), 1)
    driver_key = session.command("driver.create_from_property", reference=scale_x)
    session.command("property.set", reference=scale_y, value=2.0)
    args = dict(driver=driver_key, reference=scale_y, expected=["1.0", "1.0"])
    with pytest.raises(ValueError, match="Review the target again"):
        session.command("driver.link_property", **args)
    args["expected"][0] = str(session.command("property.get", reference=scale_y)["value"])
    args["expected"][1] = str(session.command("driver.inspect", driver=driver_key)["value"])
    session.command("driver.link_property", **args)
    assert len(session.command("driver.inspect", driver=driver_key)["formulas"]) == 2
