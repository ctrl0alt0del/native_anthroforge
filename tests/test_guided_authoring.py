import numpy as np
import pytest

from anthroforge.application import storage, vcp_format
from tests.test_skin_jobs import imported


def test_point_vcp_uses_an_anchor_defined_by_the_original_point(session, monkeypatch, tmp_path):
    imported(session, monkeypatch)
    point = session.command("construction.point.create", guided=True, position=[0.25, 0.25, 3.0])
    anchor = session.command("anchor.create", source=point)["object_id"]
    tissue = session.command("tissue.create", source=anchor, preset="CLOSED_BULK")
    session.wait()
    item = session.document.object(tissue)
    assert item.source == anchor and item.final_result.asset, (item.base_result.error, item.rest_result.error, item.intrinsic_result.error)
    guide = check_material_point(session, point)
    path = tmp_path / "guided.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    restored, _ = storage.read_package(path, session.engine)
    assert restored.object(point).guide == guide
    assert restored.object(tissue).source == anchor and restored.object(anchor).source == point


def test_fiber_and_vcp_reject_an_ordinary_bezier_without_changing_it(session, monkeypatch):
    imported(session, monkeypatch)
    points = [dict(position=p) for p in ((0.1, 0.3, 2.5), (0.4, -0.3, 2.5))]
    curve = session.command("curve.create", points=points)
    session.wait()
    before = session.document.object(curve)
    with pytest.raises(ValueError, match="geodesic Curve"):
        session.command("fiber.create", curve=curve)
    with pytest.raises(ValueError, match="Anchor, Fiber or Membrane"):
        session.command("tissue.create", source=curve)
    assert session.document.object(curve) == before


def test_retained_legacy_vcp_diagnostic_identifies_scene_and_object():
    old = {"objects": [{"kind": "tissue", "state": {"name": "Oblique", "id": "t"}}]}
    scene = {"reconstruction": {"snapshots": [{"scene": old, "id": "saved-side"}]}}
    with pytest.raises(ValueError, match="Unsupported VCP format.*saved-side.*Oblique"):
        vcp_format.require(scene)


def check_material_point(session, point):
    guide = session.document.object(point).guide
    mesh = session.assets[guide.asset].mesh
    np.testing.assert_allclose(guide.position, np.asarray(guide.weights) @ mesh.array(0)[list(guide.corners)])
    return guide
