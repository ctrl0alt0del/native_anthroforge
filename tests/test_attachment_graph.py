"""Fixed-domain graph contracts and numerical parity with the retained capture ABI."""

from dataclasses import replace
from pathlib import Path
from threading import Event

import numpy as np
import pytest

from anthroforge.core.attachment_graph import (
    Consumer,
    FrameRule,
    Gathered,
    PointSum,
    Response,
    Source,
    waves,
)
from anthroforge.core.entities import IDENTITY
from anthroforge.native import attachment_executor, attachment_plans, point_attachments


def points(mesh, records, pose=IDENTITY):
    source = Source("surface", "owner", mesh.array(0), IDENTITY, IDENTITY, "fixed")
    outputs = tuple(f"point:{i}" for i in range(len(records)))
    child = Consumer(
        "points", outputs, "surface", records, Response.POINT, FrameRule.EDGE, domain="fixed"
    )
    poses = dict(owner=pose) | {key: IDENTITY for key in outputs}
    return Gathered(poses, (source,), (child,))


@pytest.fixture
def captured(session):
    mesh = session.engine.import_mesh(Path("examples/primitives/cube.obj"), 1, False)
    locations = [[-1, 0.8, 0.7], [0.1, -0.6, 0.2], [0.5, 0.3, 1]]
    targets, records = point_attachments.capture(
        session.engine, [mesh.handle], [IDENTITY], locations
    )
    return mesh, targets, records


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_point_parity_under_affine_transform(session, captured, backend):
    mesh, targets, records = captured
    matrix = session.engine.transform([0.2, 0.4, -0.1, 17, 23, -11, -2, 0.3, 1.5])
    expected = point_attachments.resolve(session.engine, [mesh.handle], [matrix], targets, records)
    result, status = attachment_executor.execute(points(mesh, records, matrix), Event(), backend)
    np.testing.assert_allclose(result[1:, [3, 7, 11]], expected[:, [3, 7, 11]], atol=1e-12)
    assert not status.any()


def test_cycle_and_duplicate_writers_are_rejected(captured):
    mesh, _, records = captured
    graph = points(mesh, records)
    cycle = replace(graph.sources[0], pose="point:0")
    with pytest.raises(ValueError, match="Cyclic"):
        waves(replace(graph, sources=(cycle,)))
    with pytest.raises(ValueError, match="one writer"):
        waves(
            replace(graph, consumers=(*graph.consumers, replace(graph.consumers[0], key="other")))
        )


def test_domain_replacement_is_rejected_even_when_counts_match(captured):
    mesh, _, records = captured
    graph = points(mesh, records)
    with pytest.raises(ValueError, match="domain changed"):
        waves(replace(graph, sources=(replace(graph.sources[0], domain="replacement"),)))


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_failure_retains_baseline_and_blocks_descendants(captured, backend):
    mesh, _, records = captured
    graph = replace(points(mesh, records), failed=frozenset({"owner"}))
    result, status = attachment_executor.execute(graph, Event(), backend)
    np.testing.assert_array_equal(result[1:], np.tile(IDENTITY, (3, 1)))
    np.testing.assert_array_equal(status, [1, 2, 2, 2])


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_degenerate_surface_fails_without_publishing_candidate(captured, backend):
    mesh, _, records = captured
    graph = points(mesh, records)
    source = replace(graph.sources[0], vertices=np.zeros_like(mesh.array(0)))
    result, status = attachment_executor.execute(
        replace(graph, sources=(source,)), Event(), backend
    )
    np.testing.assert_array_equal(result[1:], np.tile(IDENTITY, (3, 1)))
    np.testing.assert_array_equal(status, [0, 1, 1, 1])


def test_cancelled_graph_does_not_execute(captured):
    mesh, _, records = captured
    cancel = Event()
    cancel.set()
    with pytest.raises(ValueError, match="cancelled"):
        attachment_executor.execute(points(mesh, records), cancel, "cpu")


def test_resident_plan_reuses_bindings_and_refreshes_changed_coordinates(captured):
    mesh, _, records = captured
    graph = points(mesh, records)
    plan = attachment_plans.acquire(graph)
    initial, _ = attachment_executor.execute(graph, Event(), "cuda")
    handle = plan.resident
    moved = replace(graph.sources[0], vertices=mesh.array(0) + [0.2, 0.3, -0.1])
    changed = replace(graph, sources=(moved,))
    actual, _ = attachment_executor.execute(changed, Event(), "cuda")
    expected, _ = attachment_executor.execute(changed, Event(), "cpu")
    assert attachment_plans.acquire(changed) is plan and plan.resident == handle
    np.testing.assert_allclose(actual, expected, atol=1e-12)
    restored, _ = attachment_executor.execute(graph, Event(), "cuda")
    np.testing.assert_array_equal(restored, initial)


def test_cache_eviction_keeps_an_inflight_lease_valid(captured):
    mesh, _, records = captured
    graph = points(mesh, records)
    plan = attachment_plans.acquire(graph)
    expected, _ = attachment_executor.execute(graph, Event(), "cuda")
    attachment_plans.clear()
    buffers = attachment_executor.packed(graph, plan)
    counts = attachment_executor.counts(buffers)
    assert plan.execute(attachment_executor.library("cuda"), buffers, counts) == 0
    np.testing.assert_array_equal(buffers[0], expected)


def test_long_reversal_sequence_keeps_canonical_definition(captured):
    mesh, _, records = captured
    graph = points(mesh, records)
    expected, _ = attachment_executor.execute(graph, Event(), "cuda")
    for index in range(100):
        delta = np.sin(index) * 0.1
        changed = replace(graph.sources[0], vertices=mesh.array(0) + delta)
        attachment_executor.execute(replace(graph, sources=(changed,)), Event(), "cuda")
    result, _ = attachment_executor.execute(graph, Event(), "cuda")
    np.testing.assert_array_equal(result, expected)

def mixed_graph(mesh, records):
    data = points(mesh, records[:1])
    child = replace(data.consumers[0], key="child", outputs=("child",), response=Response.FRAME)
    support = replace(data.sources[0], key="child-surface", pose="child")
    leaf = replace(data.consumers[0], source=support.key)
    poses = data.poses | {"child": IDENTITY, "out": IDENTITY}
    total = PointSum("reduce", ("out",), leaf.outputs, [0, 1], [.5], [[0, 0, 0]], [[1, 1, 1]])
    return Gathered(poses, (*data.sources, support), (leaf, child), sums=(total,))


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_anonymous_pairs_feed_direct_pose_and_weighted_output(captured, monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    mesh, _, records = captured
    graph = mixed_graph(mesh, records)
    plan = attachment_plans.acquire(graph).program
    np.testing.assert_array_equal(plan.waves, [[0, 0, 0], [1, 0, 0], [2, 0, 0], [2, 0, 1]])
    assert len(plan.pairs) == 2 and not plan.pairs.flags.writeable
    outputs, status = attachment_executor.outputs(graph, ("out", "child", "point:0"), Event())
    assert not status.any()
    np.testing.assert_allclose(outputs[0, [3, 7, 11]], 1 + .5 * outputs[2, [3, 7, 11]])
    np.testing.assert_array_equal(outputs[1], attachment_executor.execute(graph, Event())[0][2])
