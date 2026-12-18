"""Native shell integration, using the bounded guide fixture and real rest jobs."""

import numpy as np
import pytest

from anthroforge.application import storage
from anthroforge.core.inflation_modes import DIRECT
from tests.test_direct_membrane import guide, thickness
from tests.test_skin_jobs import mock_builder
from tests.test_tissue_preview import ready


@pytest.fixture
def strip(session, monkeypatch):
    mock_builder(monkeypatch)
    guide(session)
    points = [[-0.32, -0.105, 0.5], [0.32, -0.105, 0.5], [0.32, 0.105, 0.5], [-0.32, 0.105, 0.5]]
    key = session.command("membrane.create", loops=[points], interior=[0.01, 0.01, 0.5])
    target = session.command("tissue.create", source=key)
    session.wait()
    return key, target


def arrow(session, key):
    positions = [[-0.30, 0, 0.55], [0.30, 0, 0.55]]
    session.command("membrane.direction", target=key, action="draw", positions=positions)
    session.wait()


def verify_preview(session, target, changes):
    before = session.document.object(target)
    status = ready(session, target, changes=changes)
    expected = session.tissue_preview.asset.mesh.array(0).copy()
    assert session.document.object(target) == before
    session.command("tissue.preview.accept", token=status["token"])
    values = thickness(session, target)
    item = session.document.object(target)
    assert before.base_result == item.base_result
    np.testing.assert_allclose(session.assets[item.rest_result.asset].mesh.array(0), expected)
    assert item.rest_material.parts == item.parts
    return values


def test_all_normal_placements_and_undo(session, strip):
    key, target = strip
    part = session.document.object(target).parts[0]
    assert part.a.inflation.mode == part.b.inflation.mode == "EDGE_BAND"
    arrow(session, key)
    for mode in DIRECT:
        changes = dict(mode=mode, edge_width=0.08, minimum=0.001, power=0.7)
        if mode == "MEDIAL_SPOKES":
            changes.update(spoke_split=0., spoke_tilt=0.)
        values = verify_preview(session, target, changes)
        assert values[0].min() == pytest.approx(1)
        assert 10 < values[0].max() <= 20.00001
        np.testing.assert_allclose(values[1], 0, atol=1e-8)
    session.command("undo")
    assert session.document.object(target).parts[0].a.inflation.mode == DIRECT[-2]


def test_mixed_sides_and_reopen(session, strip, tmp_path):
    key, target = strip
    arrow(session, key)
    session.command("tissue.configure", target=target, changes=dict(both_sides=True))
    session.command("tissue.inflation", target=target, changes=dict(mode="BETA", peak=0.3))
    changes = dict(mode="SUPERELLIPSE", apex=-0.4, section_exponent=4)
    session.command("tissue.inflation", target=target, side="b", changes=changes)
    a, b = thickness(session, target)
    assert a.max() > 10 and b.max() > 10 and not np.allclose(a, b)
    path = tmp_path / "mixed.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    doc, _ = storage.read_package(path, session.engine)
    assert doc.object(target).parts == session.document.object(target).parts
    assert doc.object(target).final_material.parts == doc.object(target).parts


def test_invalid_modes_and_direction_guard(session, strip):
    _, target = strip
    original = session.document
    for mode in ("NORMAL", "LONGITUDINAL", "FUTURE", "BETA", "SUPERELLIPSE"):
        with pytest.raises(ValueError):
            session.command("tissue.inflation", target=target, changes=dict(mode=mode))
        assert session.document == original
    changes = dict(mode="SCREENED_POISSON", screen_length=0.03, amount=0.02)
    values = verify_preview(session, target, changes)
    assert 0 < values[0].max() < 20


def test_field_and_preset(session, strip):
    _, target = strip
    initial = thickness(session, target)
    session.command("tissue.field.create", target=target, name="INFLATION", value=0.25)
    changed = thickness(session, target)
    np.testing.assert_allclose(changed[0] - initial[0], 5, atol=1e-7)
    session.command("tissue.inflation", target=target, changes=dict(mode="SCREENED_POISSON"))
    session.wait()
    session.command("tissue.preset.apply", target=target, preset="MUSCLE")
    np.testing.assert_allclose(thickness(session, target), changed, atol=1e-7)


def dormant_direction(session, strip, hidden):
    key, target = strip
    arrow(session, key)
    session.command("tissue.configure", target=target, changes=dict(both_sides=True))
    session.command("tissue.inflation", target=target, side="b", changes=dict(mode="SUPERELLIPSE"))
    if hidden:
        session.command("tissue.configure", target=target, changes=dict(both_sides=False))
    else:
        session.command("tissue.inflation", target=target, side="b", changes=dict(enabled=False))
    identity = session.document.object(key).arrows[0].id
    session.command("membrane.direction", target=key, action="delete", arrow=identity)
    session.wait()
    assert session.document.object(target).result.status == "ready"


@pytest.mark.parametrize("hidden", [False, True])
def test_no_directional_reactivation_without_arrow(session, strip, hidden):
    key, target = strip
    dormant_direction(session, strip, hidden)
    operation = "tissue.configure" if hidden else "tissue.inflation"
    enable = dict(side="b", changes=dict(enabled=True))
    args = dict(changes=dict(both_sides=True)) if hidden else enable
    before = session.document, session.history.cursor
    with pytest.raises(ValueError, match="side B.*directions"):
        session.command(operation, target=target, **args)
    assert before == (session.document, session.history.cursor)
    arrow(session, key)
    session.command(operation, target=target, **args)
    assert thickness(session, target)[1].max() > 0


def test_copy_retains_destination_paint_and_undo(session, strip):
    _, target = strip
    session.command("tissue.configure", target=target, changes=dict(both_sides=True))
    session.command("tissue.inflation", target=target, changes=dict(amount=0.04))
    stroke = dict(side="b", indices=[8], amount_mm=7, radius_mm=25)
    session.command("tissue.thickness", target=target, **stroke)
    before = session.document.object(target).parts[0].b
    session.command("tissue.side.copy", target=target, source="a", destination="b")
    a, b = thickness(session, target)
    assert (b - a).max() == pytest.approx(7)
    assert session.document.object(target).parts[0].b.corrections == before.corrections
    session.command("undo")
    assert session.document.object(target).parts[0].b == before


def test_failed_rest_reports_side_and_cause_through_final(session, strip, monkeypatch):
    from anthroforge.application import membrane_strategies

    def fail(*args):
        raise ValueError("Check mesh quality.")

    _, target = strip
    previous = session.document.object(target).result.asset
    monkeypatch.setattr(membrane_strategies, "baseline", fail)
    session.command("tissue.inflation", target=target, changes=dict(amount=0.04))
    session.wait()
    item = session.document.object(target)
    assert item.result.asset == previous
    for result in (item.rest_result, item.intrinsic_result, item.final_result, item.result):
        assert result.error == "Direct Membrane side A: Check mesh quality."


def test_disabled_a_and_side_copy(session, strip):
    _, target = strip
    session.command("tissue.configure", target=target, changes=dict(both_sides=True))
    changes = dict(mode="SCREENED_POISSON", screen_length=0.02)
    session.command("tissue.inflation", target=target, changes=changes)
    session.command("tissue.side.copy", target=target, source="a", destination="b")
    a, b = thickness(session, target)
    np.testing.assert_allclose(a, b, atol=1e-8)
    session.command("tissue.inflation", target=target, changes=dict(enabled=False))
    off, on = thickness(session, target)
    np.testing.assert_allclose(off, 0)
    np.testing.assert_allclose(on, b)


def test_direct_presets_and_profile_guard(session, strip):
    from anthroforge.application import tissue_operations
    from anthroforge.core import tissue_policy, tissue_presets

    key, target = strip
    source = session.document.object(key)
    for row in tissue_presets.available(source):
        item = tissue_operations.definition(source, "Tissue", row["id"])
        tissue_policy.validate(item, session.document.registry.records)
        assert item.parts[0].a.inflation.mode == "EDGE_BAND"
    with pytest.raises(ValueError, match="Station profiles"):
        session.command("tissue.profile.reset", target=target)
    with pytest.raises(ValueError, match="Station profiles"):
        session.command("tissue.preview", target=target, changes={}, reset="PROFILE")


def test_control_points_unavailable_for_direct_sheet(session, strip):
    _, target = strip
    before = session.document
    with pytest.raises(ValueError, match="Grid control points"):
        session.command("tissue.control.reset", target=target)
    with pytest.raises(ValueError, match="Grid control points"):
        session.command("tissue.preview", target=target, changes={}, reset="CONTROL")
    with pytest.raises(ValueError, match="Grid control points"):
        session.command("tissue.inflation", target=target, changes=dict(control=[0, 1, 2]))
    assert before == session.document


def test_pending_law_cannot_replace_accepted_geometry(session, strip, tmp_path):
    _, target = strip
    accepted = session.document.object(target).final_material
    session.command("update_mode", entity=target, mode="MANUAL")
    changes = dict(mode="SCREENED_POISSON", screen_length=0.02)
    session.command("tissue.inflation", target=target, changes=changes)
    path = tmp_path / "pending.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    doc, _ = storage.read_package(path, session.engine)
    assert doc.object(target).final_material == accepted
    assert doc.object(target).parts[0].a.inflation.mode == "SCREENED_POISSON"
    session.command("evaluate", entities=[target])
    session.wait()
    assert session.document.object(target).final_material.parts == doc.object(target).parts


def test_stale_law_preview_is_rejected(session, strip):
    _, target = strip
    candidate = ready(session, target, changes=dict(mode="SCREENED_POISSON"))
    session.command("tissue.inflation", target=target, changes=dict(edge_width=0.021))
    session.wait()
    assert session.command("tissue.preview.status")["state"] == "stale"
    with pytest.raises(ValueError, match="current successful"):
        session.command("tissue.preview.accept", token=candidate["token"])
    assert session.document.object(target).parts[0].a.inflation.mode == "EDGE_BAND"


def test_width_formula_and_manual_geometry_check(session, strip):
    from anthroforge.application.issues.tissue_geometry import NAME
    from tests.test_driving_formulas import driver, reference, result

    _, target = strip
    before = thickness(session, target)[0]
    path = reference(target, ("parts", "@main", "a", "inflation", "edge_width"))
    _, formula = driver(session, target, "value * m", value=0.15, path=path)
    after = thickness(session, target)[0]
    assert result(session, formula).status == "ready"
    assert after.max() < before.max()
    session.command("tissue.inspect.check", target=target)
    session.wait()
    assert session.issues.repository.states[NAME, target + ":final"].status == "COMPLETE"


def test_retarget_reviews_both_sides_and_replaces_accepted_laws(session, strip):
    from tests.test_tissue_retarget import anchor, apply, assess

    membrane, target = strip
    point = anchor(session, None)
    session.wait()
    for source, mode in ((point, "RADIAL"), (membrane, "EDGE_BAND")):
        token, review = assess(session, target, source)
        assert {"mode:main/a", "mode:main/b"} <= {row["key"] for row in review["changes"]}
        apply(session, token, review)
        item = session.document.object(target)
        assert item.source == source
        assert item.parts[0].a.inflation.mode == item.parts[0].b.inflation.mode == mode
        assert item.parts == item.final_material.parts


def test_disabled_baseline_keeps_the_independent_a_field(session, strip):
    _, target = strip
    session.command("tissue.configure", target=target, changes=dict(both_sides=True))
    session.command("tissue.field.create", target=target, name="INFLATION", value=0.25)
    session.command("tissue.inflation", target=target, changes=dict(enabled=False))
    a, b = thickness(session, target)
    np.testing.assert_allclose(a, 5, atol=1e-7)
    assert b.max() > 10
