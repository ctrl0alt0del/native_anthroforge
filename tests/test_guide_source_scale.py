"""Exercise guide-only offset transport with rotated, nonuniform and reflected source frames."""

import json
from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from anthroforge.application import (
    guide_attachment_capture,
    guide_attachment_transport,
    skin_assets,
)
from anthroforge.core.attachment_graph import Gathered, OffsetTransport, Source, point_response
from anthroforge.core.entities import IDENTITY
from anthroforge.native import attachment_executor, point_attachments
from tests.test_guide_multiple_attachments import two_bones


def with_frames(request, matrices):
    rows = tuple(replace(row, frame=tuple(matrix.ravel())) for row, matrix in
                 zip(request.capture.sources, matrices, strict=True))
    return replace(request, capture=replace(request.capture, sources=rows))


def positions(request, definition):
    return guide_attachment_transport.transported(request, definition, Event()).array(0)


def stretched_fixture(session):
    request, shell, payload = two_bones(session)
    matrix = session.engine.transform([.1, .2, -.3, 20, -12, 41, -1.2, .75, 1.4])
    capture = np.asarray(matrix).reshape(4, 4)
    baseline = with_frames(request, (capture, np.eye(4)))
    asset = guide_attachment_capture.capture(baseline, shell, payload)
    current = capture @ np.diag([1.35, .92, 1.08, 1])
    edited = with_frames(request, (current, np.eye(4)))
    return baseline, edited, asset, current @ np.linalg.inv(capture)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_only_edited_contributor_scales_its_complete_point(session, monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    baseline, edited, asset, relative = stretched_fixture(session)
    points = asset.arrays["vertices"]
    try:
        # The stationary cube screens corner 7 from the edited cube at capture.
        edited_points = asset.arrays["point_ids"][asset.arrays["targets"] == 0]
        np.testing.assert_array_equal(edited_points, np.arange(7))
        expected = points @ relative[:3, :3].T + relative[:3, 3]
        expected[7] = points[7]
        for request, coordinates in ((edited, expected), (baseline, points), (edited, expected)):
            np.testing.assert_allclose(positions(request, asset), coordinates, atol=1e-12, rtol=0)
    finally:
        baseline.scene.close()


def legacy_weighted(asset):
    info = json.loads(asset.metadata)
    info.pop("offset_transport")
    info.update(schema=2, capture_policy="inverse_square_contributors_with_nearby_vertices")
    arrays = dict(asset.arrays)
    arrays["weights"] = np.full(len(arrays["weights"]), .375)
    return skin_assets.create(arrays, info)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_saved_weighted_frames_keep_rigid_offsets(session, monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    baseline, edited, fresh, _ = stretched_fixture(session)
    legacy = legacy_weighted(fresh)
    rows = edited.capture.sources
    a = legacy.arrays
    try:
        poses = point_attachments.resolve(session.engine, [r.mesh.handle for r in rows],
                                          [r.frame for r in rows], a["targets"], a["bindings"])
        expected = a["vertices"].copy()
        np.add.at(expected, a["point_ids"], (poses[:, [3, 7, 11]] - a["references"]) * .375)
        np.testing.assert_allclose(positions(edited, legacy), expected, atol=1e-12, rtol=0)
    finally:
        baseline.scene.close()


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_two_anonymous_pairs_on_one_source_can_use_different_offset_rules(backend):
    surface = Source("x", "p", [(0, 0, 0), (1, 0, 0), (0, 1, 0)], IDENTITY, IDENTITY)
    poses = {"p": np.diag([1., 1., 3., 1.]).ravel(), "a": IDENTITY, "b": IDENTITY}
    record = np.zeros((1, 28))
    record[0, :6] = (0, 1, 2, 1, 0, 0)
    record[0, 17] = 2.0
    nodes = (point_response("first", ("a",), surface, record),
             point_response("second", ("b",), surface, record, OffsetTransport.SOURCE_AFFINE))
    graph = Gathered(poses, (surface,), nodes)
    result, status = attachment_executor.execute(graph, Event(), backend)
    assert not status.any()
    np.testing.assert_array_equal(result[1:, 11], [2., 6.])
