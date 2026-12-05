"""The facade receives one combined mesh and only the guide can absorb contact."""

from threading import Event

import numpy as np
import pytest

from anthroforge.application import guide_kinetic_facade, guide_transition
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
def test_certify_private_milestones_around_a_crossing_chord(monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    solver = Facade(3, np.arange(6).reshape(2, 3), 6, Event())
    start, target = crossing()
    guide = start[:3].copy()
    around = [guide + [x, 0, 0] for x in (2., 2., 2., 0.)]
    with pytest.raises(ValueError, match="certify"):
        guide_transition.certify(solver, start, target, guide, [])
    guide_transition.certify(solver, start, target, guide, around)
    np.testing.assert_array_equal(target, crossing()[1])
    solver.cancel.set()
    with pytest.raises(ValueError, match="cancelled"):
        guide_transition.certify(solver, start, target, guide, around)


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


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_consecutive_pose_can_use_private_clearance_with_exact_endpoints(monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    solver = Facade(3, np.arange(6).reshape(2, 3), 6, Event())
    guide = crossing()[0][:3]
    bone = 0.01 * guide + [0.4, 0.1, -0.007]
    start = np.vstack((guide, bone))
    end = start.copy()
    end[1, 2] = 1.
    end[3:, 0] += 0.1
    end[3:, 2] += end[3:, 0]
    expected = end.copy()
    with pytest.raises(ValueError, match="certify"):
        solver.step(start, end, verify=True)
    guide_transition.certify(solver, start, end, guide, [])
    np.testing.assert_array_equal(end, expected)
