"""Standalone guide deformation has no desktop or document dependencies."""

import numpy as np
import pytest

from anthroforge.native.rigidrbf import Mesh, RigidRBF

FACES = np.array([[0, 1, 2], [0, 2, 3]])
POINTS = np.array([[0., 0, 0], [10., 0, 0], [10., 10, 0], [0., 10, 0]])


def test_planar_residual_units_and_exact_return():
    source = Mesh(POINTS, FACES)
    target = Mesh(POINTS + [0., 0., 0.125], FACES)
    model = RigidRBF(target, {"bone": source}, meters_per_unit=0.001)
    moved = {"bone": Mesh(POINTS + [1, 2, 3], FACES)}
    result = model.propose(moved)
    np.testing.assert_allclose(result.points, target.points + [1, 2, 3], atol=1e-11)
    scaled = model.propose({"bone": Mesh(POINTS * 1.2, FACES)})
    assert np.isfinite(scaled.points).all() and scaled.active.all()
    assert model.propose({"bone": source}).points.tobytes() == target.points.tobytes()


def test_disconnected_inactive_bytes_and_key_order():
    twin = POINTS + 80.01
    target = Mesh(np.vstack((POINTS, twin)), np.vstack((FACES, FACES + 4)))
    model = RigidRBF(target, {"a": Mesh(POINTS, FACES), "b": Mesh(twin, FACES)}, 0.001)
    posed = {"b": Mesh(twin, FACES), "a": Mesh(POINTS + 1, FACES)}
    first = model.propose(posed)
    second = model.propose(dict(reversed(posed.items())))
    assert first.points[4:].tobytes() == twin.tobytes()
    np.testing.assert_array_equal(first.points, second.points)
    assert first.active.sum() == 4
    with pytest.raises(ValueError, match="membership"):
        model.propose({"a": posed["a"]})


def test_invalid_domains():
    mesh = Mesh(POINTS, FACES)
    model = RigidRBF(mesh, {"a": mesh})
    with pytest.raises(ValueError, match="topology"):
        model.propose({"a": Mesh(POINTS, FACES[::-1])})
    with pytest.raises(ValueError, match="projection"):
        twin = Mesh(np.vstack((POINTS, POINTS + 40)), np.vstack((FACES, FACES + 4)))
        RigidRBF(twin, {"a": mesh})


def test_folded_rotation_sign_alignment():
    from scipy.sparse import csr_matrix

    from anthroforge.native.rigidrbf.motion import aligned_blend

    quats = np.array([[0., 0., 1., 0.001], [0., 0., -1., 0.001]])
    result = aligned_blend(csr_matrix([[0.5, 0.5]]), quats)
    assert abs(result[0, 2]) == 1
