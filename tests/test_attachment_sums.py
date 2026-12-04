"""Shared-origin vector sums, fixed references, failures and CPU/CUDA agreement."""

from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from anthroforge.core.attachment_graph import Gathered, PointSum, waves
from anthroforge.native import attachment_executor, attachment_plans, point_attachment_adapter


def graph(motions, weights=None):
    baseline = np.array([[10.0, 20.0, 30.0]])
    names = tuple("frame:" + str(i) for i in range(len(motions)))
    references = np.repeat(baseline, len(names), axis=0)
    frames = point_attachment_adapter.poses(names, references + motions)
    frames |= point_attachment_adapter.poses(("out",), baseline)
    weights = np.ones(len(names)) if weights is None else np.asarray(weights)
    total = PointSum("sum", ("out",), names, [0, len(names)], weights, references, baseline)
    return Gathered(frames, (), (), sums=(total,))


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
@pytest.mark.parametrize("motions,expected", [([[1, 0, 0], [0, 2, 0]], [1, 2, 0]),
                                             ([[1, 0, 0], [1, 0, 0]], [2, 0, 0]),
                                             ([[1, 0, 0], [-1, 0, 0]], [0, 0, 0])])
def test_shared_origin_diagonal_is_sum_of_displacements(backend, motions, expected):
    result, status = attachment_executor.execute(graph(motions), Event(), backend)
    np.testing.assert_allclose(result[-1, [3, 7, 11]], np.array([10, 20, 30]) + expected)
    assert not status.any()


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_weighted_frames_and_reversal_do_not_accumulate_motion(backend):
    moving = graph([[4, 0, 0], [0, 8, 0], [0, 0, 1]], [0.5, 0.25, 1])
    for _ in range(3):
        result, status = attachment_executor.execute(moving, Event(), backend)
        np.testing.assert_allclose(result[-1, [3, 7, 11]], [12, 22, 31])
        assert not status.any()
    zero = graph(np.zeros((3, 3)), [0.5, 0.25, 1])
    result, status = attachment_executor.execute(zero, Event(), backend)
    np.testing.assert_array_equal(result[-1, [3, 7, 11]], [10, 20, 30])


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_one_failed_contribution_blocks_entire_sum(backend):
    data = replace(graph([[1, 0, 0], [0, 1, 0]]), failed=frozenset({"frame:1"}))
    result, status = attachment_executor.execute(data, Event(), backend)
    np.testing.assert_array_equal(result[-1, [3, 7, 11]], [10, 20, 30])
    np.testing.assert_array_equal(status, [0, 1, 2])


def test_sum_depends_on_other_sums_and_rejects_cycles():
    data = graph([[1, 0, 0]])
    total = data.sums[0]
    second = replace(total, key="second", outputs=("last",), inputs=("out",))
    data = replace(data, poses=data.poses | {"last": data.poses["out"]}, sums=(second, total))
    assert waves(data) == (("sum",), ("second",))
    with pytest.raises(ValueError, match="Cyclic"):
        waves(replace(data, sums=(second, replace(total, inputs=("last",)))))


@pytest.mark.parametrize("offsets", [[1, 2], [0, 1], [0, 2.5], [0, 0]])
def test_invalid_sum_segments_are_rejected(offsets):
    data = graph([[1, 0, 0], [0, 1, 0]])
    data = replace(data, sums=(replace(data.sums[0], offsets=offsets),))
    with pytest.raises(ValueError, match="Point sum"):
        attachment_executor.execute(data, Event(), "cpu")


def test_plan_identity_includes_weights_and_references():
    data = graph([[1, 0, 0]], [1])
    original = attachment_plans.acquire(data)
    changed = replace(data, sums=(replace(data.sums[0], weights=[0.5]),))
    assert attachment_plans.acquire(changed) is not original
    changed = replace(data, sums=(replace(data.sums[0], references=[[1, 2, 3]]),))
    assert attachment_plans.acquire(changed) is not original


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_overflow_does_not_publish_nonfinite_point(backend):
    data = graph([[2, 0, 0]], [1e308])
    result, status = attachment_executor.execute(data, Event(), backend)
    np.testing.assert_array_equal(result[-1, [3, 7, 11]], [10, 20, 30])
    assert status[-1] == 1
