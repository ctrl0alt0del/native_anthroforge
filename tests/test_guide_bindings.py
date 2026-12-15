"""AttachedCurve bound points live on guide layers and follow a remeshed layer (spec 8, A9)."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import storage
from anthroforge.native import skin_proxy
from tests.test_skin_jobs import build, captured_draft, imported, mock_builder

POSITIONS = ((0.1, 0.3, 2.5), (0.25, 0.0, 2.6), (0.4, -0.3, 2.5))


def curve(session, monkeypatch):
    bone = imported(session, monkeypatch)
    build(session)
    source = session.command("curve.create", points=[dict(position=p) for p in POSITIONS])
    session.wait()
    return bone, source


def path(session, source):
    item = session.document.object(source)
    return session.resources.paths[item.result.asset].path.array()[:, :3].copy()


def coarse(request):
    out = captured_draft(request)
    mesh = skin_proxy.decimate(out.mesh, out.mesh.counts[3] // 2, cancel=request.cancel)
    masks = np.ones((mesh.counts[3], 1), dtype=np.uint64)
    return replace(out, mesh=mesh, material=dict(face_contributors=masks))


def test_attach_binds_the_nearest_guide_layer_and_refuses_scp(session, monkeypatch):
    bone, source = curve(session, monkeypatch)
    ends = (session.document.object(source).points[0], session.document.object(source).points[-1])
    with pytest.raises(ValueError, match="SCP surfaces are read-only"):
        rows = [dict(point=p.id, target=bone) for p in ends]
        session.command("construction.curve.attach", curve=source, bindings=rows)
    session.command("construction.curve.attach", curve=source)
    session.wait()
    item = session.document.object(source)
    assert {(b.target, b.role) for b in item.bindings} == {("root", "GUIDE_LAYER")}
    assert all(b.guide and b.guide.layer == "root" for b in item.bindings)
    assert {s.reference.role for s in item.supports} == {"GUIDE_LAYER"}
    ends = np.array(POSITIONS)[[0, -1]]
    np.testing.assert_allclose(path(session, source)[[0, -1]], ends, atol=1e-9)


def test_remeshed_layer_relocates_bound_points_with_their_offset(session, monkeypatch):
    _, source = curve(session, monkeypatch)
    session.command("construction.curve.attach", curve=source)
    session.wait()
    before, old = path(session, source), session.document.guiding_surface.layers[0].stage
    mock_builder(monkeypatch, coarse)
    session.command("guide.checkpoint.build", checkpoint=session.document.guiding_surface.layers[0].id)
    session.wait()
    new = session.document.guiding_surface.layers[0].stage
    assert session.assets[new.asset].mesh.counts != session.assets[old.asset].mesh.counts
    item = session.document.object(source)
    assert item.result.status == "ready", item.result.error
    assert {b.guide.asset for b in item.bindings} == {new.asset}
    assert {s.material_asset for s in item.supports} == {new.asset}
    assert np.abs(path(session, source) - before).max() < 0.01


def test_binding_landmarks_are_saved(session, monkeypatch, tmp_path):
    _, source = curve(session, monkeypatch)
    session.command("construction.curve.attach", curve=source)
    session.wait()
    file = tmp_path / "bound.anthroforgex"
    session.command("save", path=str(file), blocked_policy="wait")
    document, resources = storage.read_package(file, session.engine)
    saved = document.object(source).bindings
    assert saved == session.document.object(source).bindings
    assert all(b.guide.asset in resources.meshes for b in saved)
