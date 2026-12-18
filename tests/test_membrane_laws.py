"""Rest laws have a common dimensionless range and preserve material coordinates."""

from dataclasses import replace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from anthroforge.application import membrane_strategies
from anthroforge.core.inflation_modes import DIRECT
from anthroforge.core.tissue_settings import TissueInflation
from anthroforge.native import membrane_laws as laws
from anthroforge.native import membrane_sections as sections


def grid():
    x, y = np.indices((7, 5))
    xyz = np.column_stack((x.ravel(), y.ravel(), np.zeros(x.size))) * 0.01
    first = np.arange(x.size).reshape(x.shape)[:-1, :-1].ravel()
    corners = first[:, None] + [0, 5, 6, 1]
    faces = np.vstack((corners[:, [0, 1, 2]], corners[:, [0, 2, 3]]))
    return xyz, faces


def test_registration_and_physical_width():
    assert tuple(membrane_strategies.LAWS) == DIRECT
    distance = np.array([0, 0.005, 0.01, 0.02])
    np.testing.assert_allclose(laws.edge_band(distance, 0.01, 2), [0, 0.25, 1, 1])
    with pytest.raises(ValueError, match="disconnected"):
        laws.rim_distance(csr_matrix((3, 3)), [[0, 1]])


def test_beta_has_exact_peak_and_reverses():
    u = np.array([0, 0.1, 0.3, 0.4, 0.7, 1])
    profile = laws.beta(u, 0.3, 4)
    np.testing.assert_allclose(profile, laws.beta(1 - u, 0.7, 4))
    np.testing.assert_allclose(profile[[0, 2, -1]], [0, 1, 0])
    assert laws.beta(u, 0.3, 10)[3] < profile[3]


def test_beta_endpoints_allow_only_roundoff():
    u = np.array([-np.finfo(float).eps, np.nextafter(1.0, 2.0)])
    np.testing.assert_array_equal(laws.beta(u, 0.5, 4), [0, 0])
    with pytest.raises(ValueError, match="progress"):
        laws.beta(np.array([1.0001]), 0.5, 4)


def test_superellipse_oriented_strip():
    xyz, faces = grid()
    rim = laws.rim_edges(faces)
    axis = np.array([1, 0, 0])
    u, v = sections.coordinates(xyz, faces, rim, axis)
    back, flipped = sections.coordinates(xyz, faces, rim, -axis)
    shape = laws.superellipse(u, v, 0.5, 2, 1)
    np.testing.assert_allclose(shape, laws.superellipse(back, flipped, -0.5, 2, 1))
    np.testing.assert_allclose(shape[rim], 0)
    np.testing.assert_allclose(shape.reshape(7, 5)[3, 3], 1)
    np.testing.assert_allclose(laws.superellipse(u, v, 0, 2, 1)[17], 1)


def test_split_section_rejected_and_screen_pins_inner_rim():
    xyz, faces = grid()
    faces = faces[~np.all(np.isin(faces, [11, 12, 16, 17]), axis=1)]
    rim = laws.rim_edges(faces)
    with pytest.raises(ValueError, match="continuous section"):
        sections.coordinates(xyz, faces, rim, np.array([1, 0, 0]))
    q = laws.screened_poisson(laws.operators(xyz, faces), rim, 0.01)
    np.testing.assert_allclose(q[[11, 12, 16, 17]], 0)
    assert q.max() > 0


def test_bent_sheet_preserves_intrinsic_screen_and_reflected_asymmetry():
    xyz, faces = grid()
    bent = xyz.copy()
    x = np.maximum(xyz[:, 0] - 0.03, 0)
    bent[:, 0] -= x * 0.5
    bent[:, 2] += x * np.sqrt(0.75)
    rim = laws.rim_edges(faces)
    flat = laws.screened_poisson(laws.operators(xyz, faces), rim, 0.01)
    np.testing.assert_allclose(laws.screened_poisson(laws.operators(bent, faces), rim, 0.01), flat)
    axis = np.array([1, 0, 0])
    u, v = sections.coordinates(bent, faces, rim, axis)
    other = sections.coordinates(bent * [1, -1, 1], faces, rim, axis)
    np.testing.assert_allclose(
        laws.superellipse(u, v, 0.25, 3, 1), laws.superellipse(*other, 0.25, 3, 1)
    )


def test_poisson_units_and_discrete_equation():
    xyz, faces = grid()
    rim = laws.rim_edges(faces)
    operators = laws.operators(xyz, faces)
    q = laws.screened_poisson(operators, rim, 0.01)
    scaled = laws.screened_poisson(laws.operators(xyz * 1000, faces), rim, 10)
    np.testing.assert_allclose(q, scaled)
    np.testing.assert_allclose(q[rim], 0)
    interior = q.reshape(7, 5)[1:-1, 1:-1]
    np.testing.assert_allclose(5 * q[17] - q[[12, 16, 18, 22]].sum(), 1)
    assert np.all((interior > 0) & (interior < 1))


@pytest.mark.parametrize(
    "key,value",
    [
        ("edge_width", 0),
        ("peak", 1),
        ("peak", 0),
        ("concentration", np.nan),
        ("apex", -1),
        ("section_exponent", 0.5),
        ("screen_length", np.inf),
    ],
)
def test_invalid_parameters(key, value):
    with pytest.raises(ValueError):
        replace(TissueInflation(mode="EDGE_BAND"), **{key: value})
