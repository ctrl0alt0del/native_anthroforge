import numpy as np
import pytest

from anthroforge.application import storage, vcp_format
from tests.test_skin_jobs import imported


def test_point_vcp_uses_the_original_snapped_construction(session, monkeypatch, tmp_path):
    imported(session, monkeypatch)
    point = session.command("construction.point.create", position=[0.25, 0.25, 3.0])
    tissue = session.command("tissue.create", source=point, preset="CLOSED_BULK")
    session.wait()
    item = session.document.object(tissue)
    assert item.source == point and item.final_result.asset, (item.base_result.error, item.rest_result.error, item.intrinsic_result.error)
    guide = session.document.object(point).guide
    mesh = session.assets[guide.asset].mesh
    np.testing.assert_allclose(guide.position, np.asarray(guide.weights) @ mesh.array(0)[list(guide.corners)])
    path = tmp_path / "guided.anthroforge"
    session.command("save", path=str(path), blocked_policy="wait")
    restored, _ = storage.read_package(path, session.engine)
    assert restored.object(point).guide == guide
    assert restored.object(tissue).source == point


def test_bezier_becomes_geodesic_without_duplicate_construction(session, monkeypatch):
    imported(session, monkeypatch)
    points = [dict(position=p) for p in ((0.1, 0.3, 2.5), (0.4, -0.3, 2.5))]
    curve = session.command("curve.create", points=points)
    session.wait()
    tissue = session.command("tissue.create", source=curve)
    session.wait()
    item = session.document.object(tissue)
    assert session.document.object(curve).engine == "GEODESIC"
    assert item.source == curve and item.final_result.asset, (item.base_result.error, item.rest_result.error, item.intrinsic_result.error)


def test_retained_legacy_vcp_diagnostic_identifies_scene_and_object():
    old = {"objects": [{"kind": "tissue", "state": {"name": "Oblique", "id": "t"}}]}
    scene = {"reconstruction": {"snapshots": [{"scene": old, "id": "saved-side"}]}}
    with pytest.raises(ValueError, match="Unsupported VCP format.*saved-side.*Oblique"):
        vcp_format.require(scene)
