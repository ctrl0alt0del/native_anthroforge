"""Open Membrane end spans need connected material support on a curved guide."""

from types import SimpleNamespace

import numpy as np
import pytest

from anthroforge.application import guide_loft_support, guide_projection
from anthroforge.core.curve_uses import CurveUse
from anthroforge.core.membranes import Membrane


def ridge(engine, height=.15, split=False):
    profile = [(-.1, -height / 2), (.2, height), (.2, height), (1.1, -height / 8)]
    vertices = [(x, y, z) for x, z in profile for y in (-1., 1.)]
    a, b = (4, 5) if split else (2, 3)
    faces = [0, 2, 3, 0, 3, 1, a, 6, 7, a, 7, b]
    return engine.create_mesh(vertices, faces, np.arange(0, 13, 3))


def rail(mesh, x):
    points = np.array([(x, y, 0.) for y in (-.35, .35)])
    _, _, corners = guide_projection.project(mesh, points)
    path = SimpleNamespace(array=lambda: points, closed=False)
    return SimpleNamespace(path=path, material=points, capture=SimpleNamespace(records=corners))


def resolve(mesh, points, **kwargs):
    uses = tuple(CurveUse(key, mode="SHAPE_ONLY") for key in ("a", "b"))
    source = Membrane(name="Sheet", curves=uses, across=(19,), **kwargs)
    doc = SimpleNamespace(object=lambda key: SimpleNamespace(result=SimpleNamespace(asset=key)))
    resources = SimpleNamespace(paths={"a": rail(mesh, 0.), "b": rail(mesh, 1.)})
    grid = np.array([(x, y, 0.) for x in np.linspace(0, 1, 21) for y in (-.35, 0., .35)])
    samples = np.asarray(points)
    return guide_loft_support.loft_material(doc, resources, source, mesh, samples, 0, grid)


def test_exact_stations_can_cross_a_short_steep_face(session):
    mesh = ridge(session.engine)
    samples = np.array([[.05, .35, 0.], [.1, 0., 0.]])
    points, faces = resolve(mesh, samples)
    np.testing.assert_allclose(points, [[.032, .35, .024], [.064, 0., .048]], atol=1e-9)
    assert len(faces)


def test_open_end_cannot_bridge_disconnected_faces(session):
    with pytest.raises(ValueError, match="ambiguous guide support"):
        resolve(ridge(session.engine, split=True), [[.05, .35, 0.]])


def test_between_stations_still_needs_ordinary_rail_support(session):
    with pytest.raises(ValueError, match="ambiguous guide support"):
        resolve(ridge(session.engine), [[.05, .34, 0.]])


def test_connected_but_excessively_deep_section_cannot_override_distance(session):
    with pytest.raises(ValueError, match="ambiguous guide support"):
        resolve(ridge(session.engine, height=.26), [[.05, .35, 0.]])


def test_duplicate_station_is_not_a_unique_witness():
    grid = np.zeros((3, 2, 3))
    assert guide_loft_support.stations(grid, np.array([0, 2]), grid[1]) is None
