"""The facade receives one combined mesh and only the guide can absorb contact."""

from threading import Event

import numpy as np
import pytest

from anthroforge.application import guide_kinetic_facade
from anthroforge.native.kinetic import Facade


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
