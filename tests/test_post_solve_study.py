"""Regression checks for geometry and state carried over a post-solve weld."""

from types import SimpleNamespace

import numpy as np
import pytest

from tools.experiments.scp_guide_batches.post_solve import checkpoint, manifold, seams


def source_contacts(old):
    rows = np.zeros(3, dtype=checkpoint.FORCE)
    rows["kind"] = [0, 0, 1]
    rows["ids"] = [[0, 7, 5, 6], [3, 7, 5, 6], [6, 5, 0, 1]]
    rows["payload"][:, 0] = [101, 102, 103]
    rows.tofile(old / "checkpoint-contacts.bin")


def test_contact_indices_keys_and_history_follow_the_same_feature(tmp_path):
    old = tmp_path / "parent"
    old.mkdir()
    source_contacts(old)
    graft = SimpleNamespace(
        vertices=np.empty((6, 3)), used=np.array([0, 1, 2, 5, 6, 8]), removed=[0]
    )
    info = checkpoint.remap_contacts(
        old, graft, np.empty((5, 3)), np.array([[2, 3, 4]]), tmp_path, 3
    )
    result = np.fromfile(tmp_path / "checkpoint-contacts.bin", checkpoint.FORCE)
    assert info == dict(source_contacts=3, saved_contacts=2, cleared_contacts=1)
    np.testing.assert_array_equal(result["key"], [[0, 0, 6, 7, 8], [1, 0, 1, 6, 7]])
    np.testing.assert_array_equal(result["payload"][:, 0], [101, 103])


def test_split_rest_metric_uses_original_material_frame(tmp_path):
    parent = tmp_path / "parent"
    parent.mkdir()
    metric = np.array([[5.0, 4.0, 3.0]])
    metric.tofile(parent / "edge-metrics.bin")
    weights = np.array([[1.0, 0.0, 0.0], [0.5, 0.5, 0.0], [0.0, 0.0, 1.0]])
    graft = SimpleNamespace(donor=[0], retained=np.array([0]), pieces=[(0, weights)])
    checkpoint.copy_metrics(parent, graft, tmp_path)
    saved = np.fromfile(tmp_path / "edge-metrics.bin", "<f8").reshape(-1, 3)
    coords = np.array([[0.0, 4.0], [3.0, 0.0], [0.0, 0.0]])
    uv = weights @ coords
    expected = np.linalg.norm(np.roll(uv, -1, axis=0) - np.roll(uv, -2, axis=0), axis=1)
    np.testing.assert_allclose(saved, np.vstack((metric, expected)))


def test_multiple_boundary_loops_must_match_in_number():
    left = np.array([[0, 1, 2], [3, 4, 5]])
    points = np.array([[0, 1, 0], [0, 2, 0], [1, 1, 0], [4, 1, 0], [4, 2, 0], [5, 1, 0]], float)
    pts = np.vstack([points, points * checkpoint.FLIP])
    rec = dict(strategy="multi")
    pairs = seams.boundary_pairs(pts, left, left[::-1] + 6, rec)
    assert all(np.array_equal(a + 6, b) for a, b in pairs)
    with pytest.raises(seams.Declined, match="different numbers"):
        seams.boundary_pairs(pts, left, left[:1] + 6, rec)


def test_expanded_rim_has_every_destination_edge_and_shared_material_points():
    donor = np.array([[0, 1, 2]])
    mapping = np.array([0, 1, 2])
    vertices = np.array([[0.0, 0, 0], [2.0, 0, 0], [0.0, 2, 0], [0.5, 0, 0]])
    faces, source, split = seams.new_faces(vertices, donor, mapping, {(0, 1): [3]})
    np.testing.assert_array_equal(faces, [[0, 3, 2], [3, 1, 2]])
    np.testing.assert_array_equal(source, [0, 0])
    np.testing.assert_allclose(split[0][1][1], [0.75, 0.25, 0])
    np.testing.assert_allclose(split[1][1][0], [0.75, 0.25, 0])


def test_two_closed_shells_touching_at_one_vertex_have_a_disconnected_fan():
    tetra = np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]])
    manifold.check(tetra, np.zeros((4, 3)))
    second = np.where(tetra == 0, 0, tetra + 3)
    with pytest.raises(seams.Declined, match="disconnected vertex fan"):
        manifold.check(np.vstack((tetra, second)), np.zeros((7, 3)))
