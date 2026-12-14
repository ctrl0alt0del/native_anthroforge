from concurrent.futures import CancelledError
from threading import Event

import numpy as np
import pytest

from anthroforge.application import guide_bone_following as following


def sphere(count=400, radius=0.05, centre=(0, 0, 0)):
    rng = np.random.default_rng(3)
    points = rng.normal(size=(count, 3))
    return np.asarray(centre) + radius * points / np.linalg.norm(points, axis=1)[:, None]


def everything(guide, sources):
    return np.ones((len(guide), sources), bool)


def test_superseded_guide_stops_between_bone_fits(monkeypatch):
    bone, guide = sphere(), sphere(200, 0.052)
    cancel = Event()

    def stop(rows, reference, current, tree):
        assert not cancel.is_set()
        cancel.set()
        return rows

    monkeypatch.setattr(following, "fitted", stop)
    parts = [slice(0, len(bone))] * 2
    with pytest.raises(CancelledError):
        following.followed(guide, bone, bone, parts, everything(guide, 2), cancel)


def test_rigid_bone_motion_moves_the_guide_rigidly():
    bone, guide = sphere(), sphere(200, 0.052)
    angle = 0.4
    cos, sin = np.cos(angle), np.sin(angle)
    turn = np.array([[cos, -sin, 0], [sin, cos, 0], [0, 0, 1]])
    moved = bone @ turn.T + [0.01, -0.02, 0.03]
    result = following.followed(guide, bone, moved, [slice(0, len(bone))], everything(guide, 1))
    np.testing.assert_allclose(result, guide @ turn.T + [0.01, -0.02, 0.03], atol=1e-9)


def test_section_scale_carries_the_guide_outward_with_the_bone():
    bone, guide = sphere(), sphere(200, 0.052)
    scale = np.diag([1.4, 1.0, 1.0])
    whole = [slice(0, len(bone))]
    result = following.followed(guide, bone, bone @ scale, whole, everything(guide, 1))
    # Within a millimetre of a 20 mm widening, and still outside the widened bone.
    np.testing.assert_allclose(result, guide @ scale, atol=1e-3)
    assert (np.linalg.norm(result @ np.linalg.inv(scale), axis=1) > 0.05).all()


def test_a_farther_uncaptured_bone_does_not_pull_the_guide():
    captured, other = sphere(), sphere(centre=(0.3, 0, 0))
    reference = np.vstack((captured, other))
    current = np.vstack((captured + [0, 0.1, 0], other + [0, -0.1, 0]))
    guide = sphere(50, 0.052)
    parts = [slice(0, len(captured)), slice(len(captured), len(reference))]
    allowed = np.zeros((len(guide), 2), bool)
    allowed[:, 0] = True
    result = following.followed(guide, reference, current, parts, allowed)
    np.testing.assert_allclose(result, guide + [0, 0.1, 0], atol=1e-9)


def test_capture_without_contributor_records_allows_every_source():
    allowed = following.contributors({"vertices": np.zeros((3, 3))}, 3, 2)
    assert allowed.all()
    recorded = following.contributors({"point_ids": [0, 2], "targets": [1, 0]}, 3, 2)
    np.testing.assert_array_equal(recorded, [[False, True], [True, True], [True, False]])
