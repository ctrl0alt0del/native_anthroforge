"""Deferred native pipelines preserve geometry, query, cancellation and ownership contracts."""

import numpy as np
import pytest

from anthroforge.application.assets import Asset
from anthroforge.core.entities import IDENTITY
from anthroforge.core.solidify import SolidifySettings
from anthroforge.native import components, topology
from anthroforge.native import construction as native
from anthroforge.native.mesh import GeometryEngine, NativeCancellation


@pytest.fixture
def engine():
    return GeometryEngine()


def grid(engine, closed):
    """A bent quad strip, closed into a ring when asked, standing in for a source mesh."""
    count = 9
    angles = np.linspace(0, 2 * np.pi if closed else np.pi, count, endpoint=not closed)
    rows = [(np.cos(a), np.sin(a), z) for z in (0.0, 0.4) for a in angles]
    span = count if closed else count - 1
    faces = [(i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(span)]
    return engine.create_mesh(rows, np.concatenate(faces), np.arange(0, 4 * span + 1, 4))


def deform(mesh):
    """A non-rigid edit: a hook whose weight varies across the vertices."""
    engine, points = mesh.engine, mesh.array(0)
    matrix = engine.transform([0.1, -0.05, 0.2, 12, -8, 17, 1.2, 0.8, 1.1])
    weights = np.linspace(0.1, 0.9, len(points))
    return native.deformed(mesh, native.weighted_hook(engine, points, matrix, weights, 0.4, 0))


def pipeline(source, shell, complete):
    engine = source.engine
    mesh = deform(source if complete else topology.draft(source, 0))
    matrix = engine.transform([0.3, -0.2, 0.1, 21, 32, -12, 0.8, 1.2, 1.1])
    mesh = native.deformed(mesh, components.transformed(engine, mesh.array(0), matrix))
    if shell:
        mesh = native.solidify(
            mesh, SolidifySettings(even=True, high_quality_normals=True, clamp=0.1), 0
        )
    return mesh


def equivalent(expected, actual):
    assert expected.counts == actual.counts
    for kind in range(5):
        np.testing.assert_allclose(actual.array(kind), expected.array(kind), rtol=0, atol=1e-12)
    np.testing.assert_allclose(actual.bounds, expected.bounds, rtol=0, atol=1e-12)
    for y in (-0.2, 0, 0.2):
        ray = ([0.5, y, 2], [0, 0, -1])
        a, b = (mesh.engine.pick(mesh, IDENTITY, *ray) for mesh in (expected, actual))
        assert (a is None) == (b is None)
        if a is not None:
            np.testing.assert_allclose(a, b, rtol=0, atol=1e-12)


@pytest.mark.parametrize("closed", [False, True])
@pytest.mark.parametrize("shell", [False, True])
def test_deferred_pipeline_matches_prepared_stages(engine, closed, shell):
    source = topology.finalize(grid(engine, closed), None, 0)
    expected = pipeline(source, shell, True)
    draft = pipeline(source, shell, False)
    assert draft.counts[-1] == 0
    with pytest.raises(ValueError, match="finalized"):
        engine.pick(draft, IDENTITY, [0, 0, 2], [0, 0, -1])
    equivalent(expected, topology.finalize(draft, expected, 0))
    assert draft.counts[-1] == 0


def test_cancelled_finalization_does_not_mutate_the_draft(engine):
    source = topology.finalize(grid(engine, False), None, 0)
    draft = topology.draft(source, 0)
    cancel = NativeCancellation(engine)
    cancel.set()
    with pytest.raises(ValueError, match="cancelled"):
        topology.finalize(draft, None, cancel.handle)
    equivalent(source, topology.finalize(draft, None, 0))
    assert draft.counts[-1] == 0


def test_asset_boundary_rejects_unfinished_geometry(engine):
    draft = topology.draft(topology.finalize(grid(engine, False), None, 0), 0)
    with pytest.raises(ValueError, match="finalized"):
        Asset(draft, "generated", "", 1.0, False)
    ready = topology.finalize(draft, None, 0)
    assert Asset(ready, "generated", "", 1.0, False).mesh is ready


def test_generated_concave_quad_uses_valid_initial_diagonal(engine):
    points = [[0, 0, 0], [1, 0.25, 0], [2, 0, 0], [1, 2, 0]]
    mesh = topology.finalize(engine.create_mesh(points, [0, 1, 2, 3], [0, 4]), None, 0)
    assert {frozenset(row) for row in mesh.array(3).tolist()} == {
        frozenset((0, 1, 3)),
        frozenset((1, 2, 3)),
    }
    assert engine.pick(mesh, IDENTITY, [0.5, 0.05, 1], [0, 0, -1]) is None
    assert engine.pick(mesh, IDENTITY, [1, 1, 1], [0, 0, -1]) is not None
    moved = native.deformed(mesh, [[0, 0, 0], [1, -1, 0], [2, 0, 0], [1, 2, 0]])
    np.testing.assert_array_equal(moved.array(3), mesh.array(3))
    np.testing.assert_array_equal(topology.finalize(moved, mesh, 0).array(3), mesh.array(3))
