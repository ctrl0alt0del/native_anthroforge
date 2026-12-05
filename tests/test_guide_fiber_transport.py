"""Exercise fixed material rows through the production pair executor."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import fiber_trace
from anthroforge.core.entities import IDENTITY
from anthroforge.native import guided_paths
from tests.test_guided_paths import landmarks, surface


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_trace_includes_crossing_and_reverses(session, monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    mesh = surface(session.engine)
    curve = landmarks((0.75, 0.25, 0), (0.25, 0.75, 0))
    path, faces = guided_paths.evaluate(mesh, IDENTITY, curve)
    trace = fiber_trace.capture(mesh, path, faces, IDENTITY, "g", 0)
    assert len(trace.records) == 3
    xyz = mesh.array(0).copy()
    xyz[2, 2] += 0.3
    moved = session.engine.create_mesh(xyz, mesh.array(1), mesh.array(2))
    _, material = fiber_trace.publish(moved, trace, curve, IDENTITY, 0)
    np.testing.assert_allclose(material[1], [0.5, 0.5, 0.15])
    restored, _ = fiber_trace.publish(mesh, trace, curve, IDENTITY, 0)
    np.testing.assert_allclose(restored.array(), path.array(), atol=1e-12)


def test_clearance_leaves_material_trace_on_the_guide(session):
    mesh = surface(session.engine)
    curve = landmarks((0.75, 0.25, 0), (0.25, 0.75, 0))
    path, faces = guided_paths.evaluate(mesh, IDENTITY, curve)
    trace = fiber_trace.capture(mesh, path, faces, IDENTITY, "g", 0)
    curve = replace(curve, points=(curve.points[0], replace(curve.points[1], clearance=0.004)))
    cosmetic, material = fiber_trace.publish(mesh, trace, curve, IDENTITY, 0)
    np.testing.assert_allclose(material, path.array()[:, :3], atol=1e-12)
    np.testing.assert_allclose(cosmetic.array()[:, 2], [0, 0.002, 0.004], atol=1e-12)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_fixed_centerline_retains_roll_tilt_and_radius(session, monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    mesh = surface(session.engine)
    curve = landmarks((0.2, 0, 0), (.8, 0, 0))
    curve = replace(curve, points=tuple(replace(p, tilt=.3, radius=.012) for p in curve.points))
    path, faces = guided_paths.evaluate(mesh, IDENTITY, curve)
    capture = fiber_trace.capture(mesh, path, faces, IDENTITY, "gen", 0)
    rotation = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    turned = session.engine.create_mesh(mesh.array(0) @ rotation.T, mesh.array(1), mesh.array(2))
    final, _ = fiber_trace.publish(turned, capture, curve, IDENTITY, 0)
    np.testing.assert_allclose(final.array()[:, :3], path.array()[:, :3], atol=1e-12)
    np.testing.assert_allclose(final.array()[:, 6:9], path.array()[:, 6:9] @ rotation.T, atol=1e-12)
    np.testing.assert_allclose(final.array()[:, 9:], path.array()[:, 9:], atol=1e-12)


def test_matching_vertex_count_cannot_hide_changed_index_domain(session):
    mesh = surface(session.engine)
    curve = landmarks((0.75, 0.25, 0), (0.25, 0.75, 0))
    path, faces = guided_paths.evaluate(mesh, IDENTITY, curve)
    capture = fiber_trace.capture(mesh, path, faces, IDENTITY, "gen", 0)
    changed = session.engine.create_mesh(mesh.array(0), mesh.array(3)[::-1].ravel(), mesh.array(2))
    with pytest.raises(ValueError, match="indexed domain"):
        fiber_trace.publish(changed, capture, curve, IDENTITY, 0)
