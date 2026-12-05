"""Tissues use actual attached construction, stage publications and historical state."""

import numpy as np
import pytest

from anthroforge.core.tissues import TissueVCP
from tests.conftest import CUBE
from tests.test_skin_jobs import mock_builder


@pytest.fixture(autouse=True)
def bounded_enclosure(monkeypatch):
    mock_builder(monkeypatch)


def guided_bone(session):
    bone = session.command("import", path=str(CUBE), units=1.0)["entity_id"]
    session.wait()
    return bone


def geodesic(session, corners, closed=False):
    return session.command("curve.create", engine="GEODESIC", closed=closed,
                           points=[dict(position=[x, y, 0.5]) for x, y in corners])


def footprint(session, offset=0.0):
    corners = [(x + offset, y) for x, y in ((-0.4, -0.2), (0.4, -0.2), (0.4, 0.2), (-0.4, 0.2))]
    loop = geodesic(session, corners, True)
    rails = [geodesic(session, corners[:2]), geodesic(session, corners[:1:-1])]
    session.wait()
    loop = session.command("fiber.create", curve=loop)
    rails = [session.command("fiber.create", curve=key) for key in rails]
    session.command("surface.create", curves=rails, kind="LOFT", strips=6,
                    boundaries=[loop], interior=[offset + 0.01, 0.03, 0.5])
    session.wait()
    return next(o.id for o in session.document.objects if any(u.curve == loop for u in getattr(o, "guide_boundaries", ())))


def assembly(session):
    bone = guided_bone(session)
    membrane = footprint(session)
    tissue = session.command("tissue.create", source=membrane)
    session.wait()
    session.wait()
    return bone, membrane, tissue


def mesh(session, tissue):
    item = session.document.object(tissue)
    assert item.result.status == "ready", item.result.error
    return session.assets[item.result.asset].mesh.array(0).copy()


def test_tissue_stages_use_guided_surface_and_settings_reuse_base(session):
    _, source, key = assembly(session)
    item = session.document.object(key)
    assert isinstance(item, TissueVCP), session.scheduler.errors
    assert item.base_result.asset and item.rest_result.asset and item.final_result.asset
    before, base = mesh(session, key), item.base_result
    membrane = session.document.object(source)
    session.command("tissue.inflation", target=key, changes=dict(amount=0.08))
    session.wait()
    assert session.document.object(key).base_result == base
    assert session.document.object(source) == membrane
    assert not np.array_equal(before, mesh(session, key))


def test_source_motion_propagates_and_generated_transform_is_rejected(session):
    bone, _, key = assembly(session)
    before = mesh(session, key)
    session.command("scp.transform", entity=bone, values=[0, 0, 0.3, 0, 0, 0, 1, 1, 1])
    session.wait()
    np.testing.assert_allclose(mesh(session, key), before + [0, 0, 0.3], atol=1e-8)
    with pytest.raises(ValueError, match="generated|derived|source"):
        session.command("object.transform", target=key, values=[1, 0, 0, 0, 0, 0, 1, 1, 1])


def test_tissue_preserves_source_on_delete_and_roundtrips_stages(session, tmp_path):
    _, source, key = assembly(session)
    before = session.document.object(key)
    path = tmp_path / "tissue.anthroforge"
    roundtrip(session, path)
    assert session.document.object(key) == before
    session.command("object.delete", target=key)
    assert source in session.document.registry.records
    session.command("undo")
    session.wait()
    np.testing.assert_allclose(
        mesh(session, key), session.assets[before.result.asset].mesh.array(0)
    )


def roundtrip(session, path):
    session.command("save", path=str(path), blocked_policy="wait")
    session.wait()
    session.command("open", path=str(path))
    session.wait()


def test_manual_tissue_keeps_geometry_until_explicit_evaluation(session):
    _, _, key = assembly(session)
    before = mesh(session, key)
    session.command("update_mode", entity=key, mode="MANUAL")
    session.command("tissue.inflation", target=key, changes=dict(amount=0.12))
    session.wait()
    item = session.document.object(key)
    assert item.result.status == "pending"
    np.testing.assert_array_equal(session.assets[item.result.asset].mesh.array(0), before)
    session.command("evaluate", entities=[key])
    session.wait()
    assert not np.array_equal(mesh(session, key), before)
