"""The facade receives one combined mesh and only the guide can absorb contact."""

from threading import Event
from unittest.mock import Mock

import numpy as np
import pytest

from anthroforge.application import guide_kinetic_facade
from anthroforge.native.kinetic import ContactRejection, Facade


def crossing():
    points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    start = np.vstack((points, points - [0., 0., 1.]))
    target = start.copy()
    target[3:, 2] = 1.
    return start, target


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_contact_pushes_static_guide_and_pose_replay_is_repeatable(monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    solver = Facade(3, np.arange(6).reshape(2, 3), 6, Event())
    start, target = crossing()
    result = solver.replay(start, target)
    np.testing.assert_array_equal(result[3:], target[3:])
    assert (result[:3, 2] > 1).all()
    np.testing.assert_array_equal(solver.replay(start, start), start)
    np.testing.assert_array_equal(solver.replay(start, target), result)
    solver.step(start, result, verify=True)
    with pytest.raises(ValueError, match="certify"):
        solver.step(start, target, verify=True)


def test_stationary_obstacles_allow_tangential_guide_motion(monkeypatch):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", "cpu")
    solver = Facade(3, np.arange(6).reshape(2, 3), 6, Event())
    start, _ = crossing()
    target = start.copy()
    target[:3, 0] += 0.1
    np.testing.assert_array_equal(solver.replay(start, target), target)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
@pytest.mark.parametrize("bone_height, should_snap", [(0.2, False), (-1., True)])
def test_stabilization_preserves_contact_side(monkeypatch, backend, bone_height, should_snap):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    solver = Facade(3, np.arange(6).reshape(2, 3), 6, Event())
    guide = crossing()[0][:3]
    grid = 2.0 ** -35
    raw = guide + [0, 0, 0.35 * grid]
    state = np.vstack((raw, guide + [0, 0, bone_height * grid]))
    result = guide_kinetic_facade.stabilized(solver, guide, state)
    np.testing.assert_array_equal(result, guide if should_snap else raw)


def test_unique_edges_match_row_wise_unique():
    from anthroforge.native.kinetic import unique_edges
    faces = np.random.default_rng(3).integers(0, 500, size=(4000, 3)).astype(np.int32)
    edges = np.concatenate([faces[:, [i, (i + 1) % 3]] for i in range(3)])
    expected = np.unique(np.sort(edges, axis=1), axis=0)
    np.testing.assert_array_equal(unique_edges(faces, 500), expected)
    assert unique_edges(faces, 500).dtype == np.int32


def test_roundoff_motion_returns_to_the_capture_position_and_real_motion_is_kept():
    reference = np.random.default_rng(4).uniform(-0.5, 0.5, size=(100, 3))
    points = reference + 1e-13
    points[:5] += (0.001, 0.0, 0.0)
    result = guide_kinetic_facade.unmoved(reference, points)
    np.testing.assert_array_equal(result[5:], reference[5:])
    np.testing.assert_array_equal(result[:5], points[:5])


def planes(levels):
    triangle = crossing()[0][:3]
    return np.vstack([triangle + [0, 0, z] for z in levels])


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_parallel_sweeps_need_no_contact_storage(monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    start = planes(np.arange(64) * 0.01)
    target = start + [0, 0, 1]
    solver = Facade(96, np.arange(len(start)).reshape(-1, 3), len(start), Event())
    solver.step(start, target)
    assert solver.stats.peak_pairs == 0
    np.testing.assert_array_equal(target, start + [0, 0, 1])
    target[-3:, 2] = -1  # A crossing inside the last group must survive pruning.
    with pytest.raises(ContactRejection, match="certify"):
        solver.step(start, target, verify=True)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_correction_can_expose_a_previously_separated_obstacle(monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    solver = Facade(3, np.arange(9).reshape(3, 3), 9, Event())
    start = planes([0, -1, 0.2])
    target = planes([1, 2, 1.2])
    # Initially the upper plane travels with the guide. The lower plane pushes it through.
    with pytest.raises(ContactRejection, match="projection did not converge"):
        solver.step(start, target)
    assert solver.stats.retries >= 1
    assert solver.stats.peak_pairs == 30
    np.testing.assert_array_equal(target, planes([1, 2, 1.2]))


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_new_contact_with_stationary_pair_inside_first_allowance(monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    solver = Facade(3, np.arange(9).reshape(3, 3), 9, Event())
    start = planes([0, -0.0001, 0.0001])
    target = planes([0, 0.0002, 0.0001])
    with pytest.raises(ContactRejection, match="did not converge"):
        solver.step(start, target)
    assert solver.stats.retries == 0
    np.testing.assert_array_equal(target, planes([0, 0.0002, 0.0001]))
    released = planes([0, -0.0002, 0.0001])
    np.testing.assert_array_equal(solver.replay(start, released), released)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_cancel_during_native_search_leaves_trial_unchanged(monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    cancel = Mock()
    cancel.is_set.side_effect = iter((False, False, True))
    start, target = crossing()
    solver = Facade(3, np.arange(6).reshape(2, 3), 6, cancel)
    with pytest.raises(ValueError, match="cancelled"):
        solver.step(start, target)
    np.testing.assert_array_equal(target, crossing()[1])
