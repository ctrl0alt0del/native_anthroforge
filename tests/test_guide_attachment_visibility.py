"""Open-segment visibility and closest fallback through guide capture."""

from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from anthroforge.application import (
    guide_attachment_capture,
    guide_attachment_visibility,
    skin_assets,
)
from anthroforge.native import segment_queries, topology
from tests.test_guide_attachment_lifecycle import built, move, stage


def plates(engine, levels, wide):
    large = [(-2, -2), (3, -2), (-2, 3)]
    small = [(0, 0), (.1, 0), (0, .1)]
    xyz = [(x, y, z) for i, z in enumerate(levels) for x, y in (large if wide or i else small)]
    return engine.create_mesh(xyz, np.arange(len(xyz)), np.arange(0, len(xyz) + 1, 3))


def capture(session, source_levels, guide_levels, masks):
    e = session.engine
    source = plates(e, [0], True)
    rows = {str(i): SimpleNamespace(mesh=source, frame=e.transform([0, 0, z, 0, 0, 0, 1, 1, 1]))
            for i, z in enumerate(source_levels)}
    payload = skin_assets.create(
        {"face_contributors": np.asarray(masks, dtype=np.uint64)[:, None]},
        {"construction": {"enclosures": [{"entity": "0"}, {"entity": "1"}]}},
    )
    guide = plates(e, guide_levels, False)
    request = SimpleNamespace(engine=e, cancel=0)
    return guide_attachment_capture.records(request, guide, payload, rows)


@pytest.mark.parametrize(("levels", "expected"), [
    ([1, 2], 0),             # The nearer contributing SCP screens the farther one.
    ([2, -1, .5, -.5], 1),   # Two noncontributors block both candidates.
    ([1, -1, .5, -.5], 0),   # Equidistant blocked candidates use stable target order.
])
def test_physical_visibility_and_closest_fallback(session, levels, expected):
    arrays = capture(session, levels, [0], [3])
    np.testing.assert_array_equal(arrays["point_ids"], np.arange(3))
    np.testing.assert_array_equal(arrays["targets"], np.full(3, expected))
    np.testing.assert_array_equal(arrays["weights"], np.ones(3))


def test_another_guide_sheet_screens_the_frame(session):
    arrays = capture(session, [-1, 2], [0, .5], [3, 2])
    np.testing.assert_array_equal(arrays["point_ids"], np.arange(6))
    np.testing.assert_array_equal(arrays["targets"], [0, 0, 0, 1, 1, 1])


def test_open_segments_exclude_endpoints_and_incident_faces(session):
    mesh = topology.draft(plates(session.engine, [0], True), 0)
    starts = [[0, 0, -1], [0, 0, -1], [0, 0, 0], [0, 0, 0], [0, 0, -1], [-4, 0, 0]]
    ends = [[0, 0, 1], [0, 0, 0], [0, 0, 1], [0, 0, 0], [0, 0, 1], [0, 0, 0]]
    hits = segment_queries.obstructed(mesh, starts, ends, [-1, -1, -1, -1, 0, -1], 0)
    np.testing.assert_array_equal(hits, [True, False, False, False, False, True])


def test_value_edits_reuse_saved_contributors(session, monkeypatch):
    root, _ = built(session, monkeypatch)
    previous = stage(session)
    with patch.object(guide_attachment_visibility, "select", side_effect=AssertionError) as select:
        move(session, root, .2)
    assert stage(session).asset != previous.asset
    assert stage(session).attachment == previous.attachment
    select.assert_not_called()
