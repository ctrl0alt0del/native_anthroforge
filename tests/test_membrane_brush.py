"""Stroke-level contracts for direct Membrane edits."""

import numpy as np
import pytest

from anthroforge.application import membrane_geometry, storage
from tests.test_direct_membrane import draw, thickness


def test_miss_does_not_record_a_future_correction(session):
    key = draw(session)
    tissue = session.command("tissue.create", source=key)
    session.wait()
    before = session.document
    session.command("tissue.thickness", target=tissue, amount_mm=5, positions=[[.39, .12, .55]], radius_mm=25)
    session.wait()
    assert session.document == before


def centers(session, target, values):
    item = session.document.object(target)
    xyz = session.assets[item.base_result.asset].mesh.array(0)
    first = int(values.argmax())
    distances = np.linalg.norm(xyz - xyz[first], axis=1)
    return [first, int(np.argmin(abs(distances - .03)))]


def test_thickness_has_one_footprint_per_gesture(session, tmp_path):
    tissue = session.command("tissue.create", source=draw(session))
    baseline = thickness(session, tissue)[0]
    indices = centers(session, tissue, baseline)
    for pair in (indices, indices[::-1]):
        session.command("tissue.thickness", target=tissue, amount_mm=-5, indices=pair, radius_mm=60)
        assert (thickness(session, tissue)[0] - baseline)[indices] == pytest.approx([-5, -5])
    path = tmp_path / "strokes.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    doc, _ = storage.read_package(path, session.engine)
    assert [c.continuation for c in doc.object(tissue).parts[0].a.corrections] == [False, True] * 2
    session.command("tissue.thickness", target=tissue, indices=indices, radius_mm=60, erase=True)
    assert thickness(session, tissue)[0] == pytest.approx(baseline)


def midpoint(session, key, count):
    item = session.document.object(key)
    a, b = [np.asarray(p.hit.position) for p in item.loops[0][3:5]]
    stroke = np.linspace(.25, .75, count)[:, None] * (b - a) + a
    session.command("membrane.boundary", target=key, action="add", positions=stroke.tolist(), radius_mm=40)
    session.wait()
    guide = session.assets[item.guide_interior.asset].mesh
    path = membrane_geometry.coordinates(guide, session.document.object(key).routes[0])
    low = path[path[:, 1] < -.28]
    points = low[np.argsort(low[:, 0])]
    session.command("undo")
    session.wait()
    return np.interp((a[0] + b[0]) / 2, points[:, 0], points[:, 1])


def test_sparse_add_covers_the_whole_drag(session):
    key = draw(session)
    sparse = midpoint(session, key, 2)
    assert sparse < -.338
    assert sparse == pytest.approx(midpoint(session, key, 32), abs=.001)
