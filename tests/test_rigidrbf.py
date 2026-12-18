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


def test_no_local_driver_rejects_cross_sheet_weight_substitution():
    upper = POINTS + [0, 0, .1]
    target = Mesh(np.vstack((POINTS, upper)), np.vstack((FACES, FACES + 4)))
    tiny = Mesh(POINTS * .01, FACES)
    with pytest.raises(ValueError, match="No eligible local driver"):
        RigidRBF(target, {"a": tiny, "b": Mesh(upper, FACES)})


def test_unweighted_driver_is_reported_and_can_move_without_deforming():
    mesh = Mesh(POINTS, FACES)
    far = Mesh(POINTS + [0, 0, 2], FACES)
    model = RigidRBF(mesh, {"near": mesh, "far": far})
    assert model.unsupported == ("far",)
    proposal = model.propose({"near": mesh, "far": Mesh(far.points + 1, FACES)})
    assert not proposal.active.any()
    assert proposal.points.tobytes() == mesh.points.tobytes()


def test_folded_rotation_sign_alignment():
    from scipy.sparse import csr_matrix

    from anthroforge.native.rigidrbf.motion import aligned_blend

    quats = np.array([[0., 0., 1., 0.001], [0., 0., -1., 0.001]])
    result = aligned_blend(csr_matrix([[0.5, 0.5]]), quats)
    assert abs(result[0, 2]) == 1


def test_binding_observes_cancellation_between_sources():
    mesh = Mesh(POINTS, FACES)
    polls = []

    def stop():
        polls.append(True)
        if len(polls) == 2:
            raise InterruptedError()

    with pytest.raises(InterruptedError):
        RigidRBF(mesh, {"one": mesh, "two": mesh}, cancel=stop)


def test_idle_binding_leases_are_exclusive_and_bounded():
    from anthroforge.application.guide_rigidrbf import Bindings

    mesh = Mesh(POINTS, FACES)
    model = RigidRBF(mesh, {"one": mesh})
    cache = Bindings(model.size())
    cache.release("first", model)
    cache.release("second", model)
    assert cache.take("first") is None
    assert cache.take("second") is model
    assert cache.take("second") is None
