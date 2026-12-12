"""Regression for a control whose two adjacent arcs have no surviving surface anchors."""

import numpy as np
import pytest

from anthroforge.application import graph_assets, graph_editor
from anthroforge.application import graph_editor_shape as shape
from anthroforge.native import bone_skin
from anthroforge.native.mesh import GeometryEngine
from tests.graph_fixtures import add_graph, graph_path
from tests.test_graph_construction import settle, vertices


@pytest.fixture(scope="module")
def capsule():
    return graph_editor.open_file(GeometryEngine(), graph_path())[1]


def winding(vertices, faces, point):
    """Independent solid-angle sum, including overlapping sheets."""
    directions = vertices - point
    unit = directions / np.linalg.norm(directions, axis=1)[:, None]
    a, b, c = unit[faces].transpose(1, 0, 2)
    det = np.sum(a * np.cross(b, c), axis=1)
    scale = 1 + np.sum(a * b + b * c + c * a, axis=1)
    return np.arctan2(det, scale).sum() / (2 * np.pi)


def assert_enclosed(state, values, result):
    rest = state.document.shape.rest
    points = state.built.arrays["control_points"] + values[:, :3]
    assert result.shape == rest.vertices.shape
    for point in points:
        assert winding(result, rest.triangles, point) > 0.5


@pytest.mark.parametrize("delta", [(0, 2, 0), (0, -8, 0), (0, 2, -1)])
def test_sparse_handle_moves_its_surface_without_rebinding(capsule, delta):
    values = shape.moved(capsule, 5, delta)
    preview = shape.preview(capsule, values)
    assert_enclosed(capsule, values, preview)
    edited = shape.set_controls(capsule, values)
    assert edited.binding is capsule.binding
    assert edited.document.shape.rest is capsule.document.shape.rest
    np.testing.assert_array_equal(edited.shaped, preview)
    np.testing.assert_array_equal(shape.preview(edited, shape.reset(edited)), capsule.shaped)


def test_point_skinning_remains_independent_of_the_surface(capsule):
    rest = capsule.document.shape.rest
    points = bone_skin.Binding(capsule.built, rest.vertices, rest.sources)
    values = shape.moved(capsule, 5, (0, 2, 0))
    target = capsule.built.arrays["control_points"][5] + values[5, :3]
    assert points.deform(values)[:, 1].max() < target[1]
    for edit in [shape.scaled(capsule, 5, (1, 2, 1)), shape.turned(capsule, 5, (0, 0.1, 0))]:
        np.testing.assert_array_equal(points.deform(edit), shape.preview(capsule, edit))


def test_second_translation_preserves_the_first_through_reload_and_bake(capsule, tmp_path):
    first = shape.set_controls(capsule, shape.moved(capsule, 5, (0, 2, 0)))
    values = shape.moved(first, 6, (0, 0, 2))
    edited = shape.set_controls(first, values)
    assert_enclosed(capsule, values, edited.shaped)
    path = tmp_path / "moved.afgraph"
    graph_editor.save(edited, path)
    engine = capsule.built.engine
    _, reopened = graph_editor.open_file(engine, path)
    np.testing.assert_array_equal(reopened.shaped, edited.shaped)
    baked, faces = graph_assets.surface(engine, reopened.document)
    np.testing.assert_array_equal(faces, capsule.document.shape.rest.triangles)
    np.testing.assert_array_equal(baked, edited.shaped)


def test_document_move_matches_preview_and_undo(session, capsule):
    entity = add_graph(session)
    before = vertices(session, entity)
    values = shape.moved(capsule, 5, (0, 2, 0))
    key = session.document.entity(entity).construction.keys[5].text()
    session.command("graph.controls.set", entity=entity, controls={key: tuple(values[5])})
    settle(session, entity)
    np.testing.assert_array_equal(vertices(session, entity), shape.preview(capsule, values))
    session.command("undo")
    settle(session, entity)
    np.testing.assert_array_equal(vertices(session, entity), before)


def test_surface_binding_rejects_invalid_indices(capsule):
    rest = capsule.document.shape.rest
    face = [[0, 1, len(rest.vertices)]]
    with pytest.raises(ValueError, match="surface index"):
        bone_skin.Binding(capsule.built, rest.vertices, rest.sources, triangles=face)


@pytest.mark.parametrize("field", [2, 3, 7])
def test_starting_a_second_edit_keeps_the_translated_shape(capsule, field):
    values = shape.moved(capsule, 5, (0, 2, 0))
    before = shape.preview(capsule, values)
    values[6, field] += 1e-6
    after = shape.preview(capsule, values)
    assert_enclosed(capsule, values, after)
    assert 0 < np.linalg.norm(after - before, axis=1).max() < 1e-4


def test_neighboring_translations_with_conflicting_corner_bounds(capsule):
    values = shape.moved(capsule, 2, (-2, 0, -2))
    values[3, :3] = (2, 2, -2)
    assert_enclosed(capsule, values, shape.preview(capsule, values))
