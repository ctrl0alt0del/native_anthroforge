"""Constrained field edits on the same guide-backed strip as inflation tests."""

import numpy as np
import pytest

from anthroforge.application import (
    guide_layer_edits,
    object_codec,
    storage,
    tissue_codec,
    vcp_format,
)
from anthroforge.core import guide_support
from anthroforge.core.inflation_modes import DIRECT
from anthroforge.native import membrane_laws, membrane_pins
from tests.test_direct_membrane import thickness
from tests.test_membrane_inflation_workflow import arrow, verify_preview
from tests.test_membrane_inflation_workflow import strip as strip
from tests.test_membrane_strategies import scene
from tests.test_tissue_preview import ready


def pins(session, target, side="a"):
    return getattr(session.document.object(target).parts[0], side).pins


def add(session, target, x=0.0, side="a", lift=-75):
    session.command("tissue.pin", action="add", target=target, side=side,
                    position=[x, 0.0, 0.5], changes=dict(lift_percent=lift, spread_mm=12))
    return pins(session, target, side)[-1]


def test_all_baselines_preview_and_rest(session, strip):
    source, target = strip
    arrow(session, source)
    add(session, target)
    session.wait()
    for mode in DIRECT:
        changes = dict(mode=mode, minimum=.001)
        if mode == "MEDIAL_SPOKES":
            changes.update(spoke_split=0., spoke_tilt=0.)
        values = verify_preview(session, target, changes)[0]
        assert values.min() >= 1 - 1e-7
        assert values.max() <= 20 + 1e-7
        assert len(pins(session, target)) == 1


def test_spread_and_remove(session, strip):
    _, target = strip
    base = thickness(session, target)[0]
    pin = add(session, target)
    small = base - thickness(session, target)[0]
    assert small.max() == pytest.approx(15)
    session.command("tissue.pin", action="update", target=target,
                    key=pin.id, changes=dict(spread_mm=55))
    wide = base - thickness(session, target)[0]
    assert wide.sum() > small.sum() and wide.min() >= -1e-8
    session.command("tissue.pin", action="remove", target=target, key=pin.id)
    assert thickness(session, target)[0] == pytest.approx(base)
    session.command("undo")
    assert thickness(session, target)[0] == pytest.approx(base - wide)


def test_overlap_floor_paint_and_side_copy(session, strip):
    _, target = strip
    session.command("tissue.configure", target=target, changes=dict(both_sides=True))
    session.command("tissue.inflation", target=target, changes=dict(minimum=.001))
    add(session, target, side="b")
    add(session, target, side="b")
    session.command("tissue.side.copy", target=target, source="a", destination="b")
    a, b = thickness(session, target)
    i = int((a - b).argmax())
    assert (a[i], b[i]) == pytest.approx((20, 1))
    session.command("tissue.thickness", target=target, side="b", indices=[i], amount_mm=5)
    assert thickness(session, target)[:, i] == pytest.approx([20, 6])
    assert not pins(session, target) and len(pins(session, target, "b")) == 2


def test_move_and_roundtrip(session, strip, tmp_path):
    _, target = strip
    pin = add(session, target, lift=50)
    before = thickness(session, target)
    session.command("tissue.pin", target=target, key=pin.id, action="update", position=[.12, 0, .5])
    assert np.max(abs(before - thickness(session, target))) > 5
    path = tmp_path / "pins.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    doc, _ = storage.read_package(path, session.engine)
    item = doc.object(target)
    assert item.parts[0].a.pins == pins(session, target) == item.rest_material.parts[0].a.pins
    assert object_codec.encode(item)["kind"] == vcp_format.PINNED
    assert guide_support.witnesses(item) == (pins(session, target)[0].hit,)
    rebound = guide_layer_edits.remap_corrections(item, [pin.hit])
    assert rebound.parts[0].a.pins == (pin,)


def test_failed_edits_are_atomic(session, strip):
    _, target = strip
    pin = add(session, target)
    thickness(session, target)
    before = session.history.cursor
    for changes in (dict(spread_mm=0), dict(lift_percent=-101), dict(lift_percent=np.inf)):
        with pytest.raises(ValueError, match="Pin"):
            session.command("tissue.pin", action="update", target=target,
                            key=pin.id, changes=changes)
    with pytest.raises(ValueError, match="inside"):
        add(session, target, x=.4)
    with pytest.raises(ValueError, match="side"):
        add(session, target, side="b")
    assert session.history.cursor == before and pins(session, target) == (pin,)


def test_manual_edit_preserves_accepted_pins_until_evaluation(session, strip):
    _, target = strip
    pin = add(session, target)
    session.wait()
    session.command("update_mode", entity=target, mode="MANUAL")
    session.command("tissue.pin", target=target, key=pin.id, action="remove")
    session.wait()
    item = session.document.object(target)
    assert not item.parts[0].a.pins and item.final_material.parts[0].a.pins == (pin,)
    assert object_codec.encode(item)["kind"] == vcp_format.PINNED
    session.command("evaluate", entities=[target])
    session.wait()
    assert object_codec.encode(session.document.object(target))["kind"] == vcp_format.GUIDED


def test_pin_invalidates_preview_and_survives_preset(session, strip):
    _, target = strip
    preview = ready(session, target, changes=dict(mode="SCREENED_POISSON"))
    pin = add(session, target)
    session.wait()
    with pytest.raises(ValueError):
        session.command("tissue.preview.accept", token=preview["token"])
    session.command("tissue.preset.apply", target=target, preset="CUSTOM")
    session.wait()
    assert pins(session, target) == (pin,)
    assert session.document.object(target).final_material.parts[0].a.pins == (pin,)


def test_pending_pin_removal_still_protects_accepted_materials():
    state = scene()["objects"][0]["state"]
    assert vcp_format.tissue_kind(state) == vcp_format.GUIDED
    material = scene()["objects"][0]["state"]
    material["parts"][0]["b"]["pins"] = [{"id": "retained"}]
    state["rest_material"] = material
    assert vcp_format.tissue_kind(state) == vcp_format.PINNED


def test_unsupported_source_rejected_before_decoding():
    data = scene("RADIAL", "guide_anchor")
    data["objects"][0]["state"]["parts"][0]["b"]["pins"] = [{}]
    with pytest.raises(ValueError, match="side B.*Direct Membrane"):
        vcp_format.require(data)


def test_cancelled_pin_and_neutral_pin(session, strip):
    _, target = strip
    before = thickness(session, target)
    add(session, target, lift=0)
    assert thickness(session, target) == pytest.approx(before)
    add(session, target, lift=45)
    add(session, target, lift=-45)
    assert thickness(session, target) == pytest.approx(before)


def test_incomplete_pin_is_rejected():
    with pytest.raises(ValueError, match="Incomplete"):
        tissue_codec.side(dict(inflation=dict(mode="BETA"), pins=[dict(hit={})]))


def sampled_response(size, check):
    x, y = np.indices((size, size))
    xyz = np.column_stack((x.ravel(), y.ravel(), np.zeros(x.size))) * (.12 / (size - 1))
    start = np.arange(x.size).reshape(x.shape)[:-1, :-1].ravel()
    corners = start[:, None] + [0, size, size + 1, 1]
    faces = np.vstack((corners[:, [0, 1, 2]], corners[:, [0, 2, 3]]))
    free = np.ones(x.size, dtype=bool)
    free[membrane_laws.rim_edges(faces)] = False
    ops = membrane_laws.operators(xyz, faces)
    groups = {.012: [([x.size // 2], [1.], 1.)]}
    response = membrane_pins.relative_change(ops, free, groups, check)
    return response.reshape(x.shape)[size // 2]


def test_pin_profile_converges_under_refinement():
    medium = sampled_response(41, lambda: None)[::2]
    fine = sampled_response(81, lambda: None)[::4]
    coarse = sampled_response(21, lambda: None)
    assert np.linalg.norm(fine - medium) < np.linalg.norm(medium - coarse)
    np.testing.assert_allclose(medium, fine, atol=.015)


def test_cancellation_between_screened_solves():
    calls = []

    def check():
        calls.append(True)
        if len(calls) == 3:
            raise ValueError("Cancelled")

    with pytest.raises(ValueError, match="Cancelled"):
        sampled_response(21, check)


def test_no_negative_response_or_rim_drift():
    xyz = np.array([[0, 0], [1, 0], [1, 1], [0, 1], [.3, .8], [.2, .7], [.6, .5]])
    faces = np.array([[0, 1, 6], [0, 6, 5], [0, 5, 3], [1, 2, 6], [2, 3, 4],
                      [2, 4, 6], [3, 5, 4], [4, 5, 6]])
    ops = membrane_laws.operators(np.column_stack((xyz, np.zeros(len(xyz)))), faces)
    free = np.arange(7) >= 4
    groups = {.1: [(faces[-1], [.3, .3, .4], .75)]}
    result = membrane_pins.relative_change(ops, free, groups, lambda: None)
    assert result.max() == pytest.approx(.75) and result.min() == 0
    assert not result[:4].any()
