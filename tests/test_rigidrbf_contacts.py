"""Only confirmed depth excess is correctable. Every modified shell needs a fresh audit."""

import numpy as np
import pytest

from anthroforge.application import guide_attachment_audit as audit
from anthroforge.application import guide_rigidrbf as worker
from anthroforge.native.rigidrbf import Mesh, Proposal, RigidRBF
from tests.test_rigidrbf import FACES, POINTS


class RecordingModel:
    def __init__(self):
        self.corrections = []

    def propose(self, *args):
        return Proposal(POINTS, np.ones(4, bool))

    def correct(self, proposal, obstacles):
        self.corrections.append(obstacles)
        return proposal


def inputs():
    return worker.Pose({}, set(), (), ("raw", "physical"))


@pytest.mark.parametrize("count", [0, 1, 3, 32])
def test_stop_at_first_passing_audit(count):
    model = RecordingModel()

    def check(points):
        if len(model.corrections) < count:
            raise audit.ContainmentError("physical", 1, True)
        return points, {"strict_valid": False, "valid": True}

    _, receipt = worker.solve(model, inputs(), check, lambda: None)
    assert receipt["lifts"] == count
    assert model.corrections == [("physical",)] * count


@pytest.mark.parametrize("correctable,limit", [(False, 0), (True, 32)])
def test_no_publication_on_uncertified_or_exhausted_candidate(correctable, limit):
    model = RecordingModel()

    def reject(points):
        raise audit.ContainmentError("raw", 0, correctable)

    with pytest.raises(audit.ContainmentError):
        worker.solve(model, inputs(), reject, lambda: None)
    assert len(model.corrections) == limit


def test_actual_intersecting_witness_lifts_active_region():
    mesh = Mesh(POINTS, FACES)
    model = RigidRBF(mesh, {"a": mesh})
    obstacle = Mesh(np.array([[2., 1., -1.], [2., 1., 1.], [4., 1., 0.]]), FACES[:1])
    initial = model.propose({"a": mesh}, obstacles=[obstacle])
    lifted = model.correct(initial, [obstacle])
    assert (lifted.points[:, 2] > 0).all()
    np.testing.assert_array_equal(initial.points, POINTS)


def test_physical_only_change_supplies_seeds():
    before = np.vstack((POINTS, POINTS))
    after = before.copy()
    after[4:, 1] += .01
    faces = np.vstack((FACES, FACES))
    spans = np.array([[0, 0], [4, 2], [8, 4]])
    original = worker.Surfaces(before, faces, spans)
    pose = worker.pose(original, worker.Surfaces(after, faces, spans), ["a"])
    assert pose.changed == {"a"} and len(pose.moved) == 2
    np.testing.assert_array_equal(pose.drivers["a"].points, POINTS)


def test_shell_integrity_always_wins():
    detail = dict(self=1, outside=1, crossings=1, depth_exceeded=1, degenerate=0)
    result = audit.rejection(None, "bones", {"closed": True}, detail)
    assert not result.correctable
