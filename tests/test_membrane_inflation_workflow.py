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


def test_four_modes_and_undo(session, strip):
    key, target = strip
    part = session.document.object(target).parts[0]
    assert part.a.inflation.mode == part.b.inflation.mode == "EDGE_BAND"
    arrow(session, key)
    for mode in DIRECT:
        changes = dict(mode=mode, edge_width=0.08, minimum=0.001, power=0.7)
        values = verify_preview(session, target, changes)
        assert values[0].min() == pytest.approx(1)
        assert 10 < values[0].max() <= 20.00001
        np.testing.assert_allclose(values[1], 0, atol=1e-8)
    session.command("undo")
    assert session.document.object(target).parts[0].a.inflation.mode == "SUPERELLIPSE"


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
