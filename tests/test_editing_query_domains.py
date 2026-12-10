"""Component identities and restrictions agree across curve, control and tissue domains."""

import json

import numpy as np

from tests.test_parametric_consumers import joined
from tests.test_tissue_field_editing import create as field
from tests.test_tissue_interaction import controller as controller
from tests.test_tissue_workflow import assembly as tissue_assembly


def test_parametric_and_junction_positions_explain_readonly_state(session):
    parametric, follower, joint = joined(session)
    result = session.command("editing.inspect", target=parametric)
    assert all(not r["position_editable"] for r in result["components"])
    result = session.command("editing.inspect", target=follower)
    linked = [r for r in result["components"] if r["reference"]["junction"] == joint]
    point = next(r for r in linked if r["reference"]["part"] == "position")
    assert not point["position_editable"] and "Parametric" in point["position_reason"]
    json.dumps(result, allow_nan=False)


def test_hook_exposes_its_frame_as_one_control_component(session, assembly):
    bone, _ = assembly
    control = session.command("control.create", entity=bone)
    session.wait()
    result = session.command("editing.inspect", target=control, category="CONTROL")
    assert [r["reference"]["part"] for r in result["components"]] == ["control"]


def test_tissue_field_points_match_desktop_and_are_weight_only(controller):
    session = controller.session
    _, _, tissue = tissue_assembly(session)
    field(session, tissue, domain="REST")
    controller.refresh()
    controller.selection_view.select(tissue)
    controller.authoring.editTissueField("pins")
    result = session.command(
        "editing.inspect", target=tissue, category="TISSUE_FIELD", context=dict(field="pins")
    )
    np.testing.assert_array_equal(
        [r["world"] for r in result["components"]], [r[1] for r in controller.authoring.rows]
    )
    assert all(r["weight_editable"] and not r["position_editable"] for r in result["components"])


def test_tissue_control_query_uses_current_part_side(controller):
    session = controller.session
    _, _, target = tissue_assembly(session)
    controller.refresh()
    controller.selection_view.select(target)
    controller.authoring.editTissueControl("main", "a")
    result = session.command("editing.inspect", target=target, category="TISSUE_CONTROL")
    assert [r["reference"] for r in result["components"]] == [
        r[0] for r in controller.authoring.rows
    ]
