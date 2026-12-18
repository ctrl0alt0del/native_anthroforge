import numpy as np

from anthroforge.application import guide_bone_following as following
from anthroforge.application.guide_follow_plans import Plans


def sphere(count=400, radius=0.05, centre=(0, 0, 0)):
    rng = np.random.default_rng(3)
    points = rng.normal(size=(count, 3))
    return np.asarray(centre) + radius * points / np.linalg.norm(points, axis=1)[:, None]


def everything(guide, sources):
    return np.ones((len(guide), sources), bool)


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


def test_compact_plan_recomputes_only_changed_affine_terms(monkeypatch):
    from unittest.mock import Mock

    guide = sphere(32, 0.052)
    reference = np.vstack([sphere(), sphere(centre=(0.002, 0, 0))])
    parts, mask = [slice(0, 400), slice(400, 800)], everything(guide, 2)
    plans = Plans()
    monkeypatch.setattr(following, "affine", Mock(wraps=following.affine))
    plans.predict(guide, reference, reference, parts, mask)
    current = reference.copy()
    current[:400, 2] += 0.1
    moved = plans.predict(guide, reference, current, parts, mask)
    assert following.affine.call_count == 3
    fresh = Plans(0).predict(guide, reference, current, parts, mask)
    np.testing.assert_array_equal(moved, fresh)


def test_cache_respects_tied_ownership_and_far_captured_bone():
    plans = Plans()
    guide, bone = sphere(10, 0.052), sphere()
    parts = [slice(0, 400), slice(400, 800)]
    reference = np.vstack([bone, bone])
    current = np.vstack([bone, bone + [0, 0, 0.02]])
    allowed = everything(guide, 2)
    both = plans.predict(guide, reference, current, parts, allowed)
    np.testing.assert_allclose(both, guide + [0, 0, 0.01], atol=1e-10)
    allowed[:, 0] = False
    one = plans.predict(guide, reference, current, parts, allowed)
    np.testing.assert_allclose(one, guide + [0, 0, 0.02], atol=1e-10)
    reference[400:] += 10
    closest = plans.predict(guide, reference, current, parts, allowed)
    np.testing.assert_allclose(closest, guide, atol=1e-10)
