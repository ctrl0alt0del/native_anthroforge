"""Native preparation preserves deformation, connectivity and mixed-frame editing."""

from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from anthroforge.application import editing_queries
from anthroforge.application.object_operations import straight_curve
from anthroforge.core.document import Document
from anthroforge.core.entities import IDENTITY
from anthroforge.desktop import authoring_actions
from anthroforge.native import components, construction, control_geometry
from anthroforge.native.mesh import NativeCancellation


def test_hook_weight_length_and_cancellation(session):
    engine = session.engine
    with pytest.raises(ValueError, match="one weight"):
        construction.weighted_hook(engine, [[0, 0, 0]] * 2, IDENTITY, (0.5,), 1.0, 0)
    cancel = NativeCancellation(engine)
    cancel.set()
    with pytest.raises(ValueError, match="cancel"):
        construction.weighted_hook(engine, [[0, 0, 0]], IDENTITY, (0.5,), 1.0, cancel.handle)


@pytest.mark.parametrize(
    "closed,group,indices",
    [
        (False, 3, [0, 1, 1, 2, 3, 4, 4, 5]),
        (True, 3, [0, 1, 1, 2, 2, 0, 3, 4, 4, 5, 5, 3]),
        (False, 0, [0, 1, 1, 2, 2, 3, 3, 4, 4, 5]),
    ],
)
def test_polyline_order_and_frames(session, closed, group, indices):
    engine = session.engine
    points = np.arange(18, dtype=float).reshape((-1, 3))
    frame = engine.transform([1, 2, 3, 15, 25, 35, -2, 3, 1])
    lines = control_geometry.polylines(engine, points, frame, closed, group)
    expected = components.transformed(engine, points[indices], frame)
    np.testing.assert_allclose(lines, expected, atol=1e-12)
    assert control_geometry.polylines(engine, [], frame).shape == (0, 3)


def test_display_buffer_validation(session):
    with pytest.raises(ValueError, match="polyline"):
        control_geometry.polylines(session.engine, [[0, 0, 0]] * 3, IDENTITY, group=2)


def framed_curve_editor(session):
    """Two standalone curves in different frames, their point rows interleaved."""
    a = replace(straight_curve(), name="A")
    matrix = session.engine.transform([1, 2, 3, 15, 25, 35, -2, 3, 1])
    b = replace(straight_curve(0.5), name="B", matrix=matrix)
    session.document = Document(objects=(a, b), update_mode="MANUAL")
    rows_a, rows_b = (control_rows(session, c.id) for c in (a, b))
    rows = [row for pair in zip(rows_a, rows_b, strict=True) for row in pair]
    return SimpleNamespace(controller=SimpleNamespace(session=session), drag_rows=rows), (a, b)


def control_rows(session, target):
    rows = editing_queries.rows(editing_queries.current(session, target, "CURVE"))
    return [row for row in rows if row[0]["part"] == "position"]


def test_grouped_edit_preserves_interleaved_frames_and_cancel(session):
    editor, curves = framed_curve_editor(session)
    before = session.document
    world = np.array([row[1] for row in editor.drag_rows]) + [0.2, -0.3, 0.1]
    session.command("begin")
    authoring_actions.apply_points(editor, world)
    actual = [control_rows(session, c.id) for c in curves]
    for index, rows in enumerate(actual):
        np.testing.assert_allclose([r[1] for r in rows], world[index::2], atol=1e-12)
    session.command("cancel")
    assert session.document.objects == before.objects


def test_grouped_transform_rejects_missing_coordinates_before_edit(session):
    editor, _ = framed_curve_editor(session)
    before = session.document
    with pytest.raises(ValueError, match="selected components"):
        authoring_actions.apply_points(editor, [])
    assert session.document is before
