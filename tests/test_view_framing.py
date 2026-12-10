from pathlib import Path

import numpy as np
import pytest

from anthroforge.desktop.controller_actions import frame_bounds
from anthroforge.native import scene
from tests.graph_fixtures import add_graph

CUBE = Path(__file__).resolve().parents[1] / "examples/primitives/cube.obj"


def extent(session, entity):
    bounds = np.array(session.assets[session.document.entity(entity).result.asset].mesh.bounds)
    return bounds[:3], bounds[3:]


def test_empty_group_frames_only_visible_descendant_geometry(session):
    root = session.command("scp.empty", name="Group")
    low, high = extent(session, add_graph(session, "box", parent=root))
    far = add_graph(session, "box", parent=root)
    offset = np.array([8, -3, 2])
    session.command("scp.transform", entity=far, values=[*offset, 0, 0, 0, 1, 1, 1])
    session.command("wait", timeout=5)
    center, radius = frame_bounds(session, session.document.entity(root), [1, 1, 1])
    np.testing.assert_allclose(center, (low + high + offset) / 2)
    assert radius == pytest.approx(max(high + offset - low))
    session.command("workspace.update", hidden=[far])
    center, radius = frame_bounds(session, session.document.entity(root), [1, 1, 1])
    np.testing.assert_allclose(center, (low + high) / 2, atol=1e-12)
    assert radius == pytest.approx(max(high - low))


def test_scene_bounds_include_rotation_reflection_and_geometry_offset(session):
    mesh = session.engine.import_mesh(CUBE, 1, False)
    matrix = session.engine.transform([3, 4, 5, 0, 0, 90, -2, 4, 1])
    frame = scene.geometry_matrix(session.engine, matrix, [1, 0, 0])
    bounds = scene.bounds(session.engine, [mesh.handle], [frame])
    np.testing.assert_allclose(bounds, [1, 1, 4.5, 5, 3, 5.5], atol=1e-7)
