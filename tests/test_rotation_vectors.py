"""Rotation vectors compose through unit quaternions (graph editor rotate gizmo, local mode)."""

import numpy as np

from anthroforge.application import rotation_vectors as rv


def _matrix(vector):
    angle = np.linalg.norm(vector)
    if angle < 1e-12:
        return np.eye(3)
    k = np.cross(np.eye(3), np.asarray(vector) / angle)
    return np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * k @ k


def test_quaternion_and_vector_round_trip():
    for v in [(0.0, 0.0, 0.0), (0.3, -0.2, 0.1), (0.0, 0.0, np.pi - 1e-6), (1e-14, 0.0, 0.0)]:
        q = rv.quaternion(v)
        assert np.isclose(np.linalg.norm(q), 1.0) or np.linalg.norm(v) < 1e-12
        assert np.allclose(rv.vector(q), v, atol=1e-12)
    assert np.allclose(rv.vector(-rv.quaternion((0.4, 0.0, 0.0))), (0.4, 0.0, 0.0))


def test_compose_matches_matrix_products():
    turn, rotation = np.array([0.0, 0.5, 0.2]), np.array([0.7, -0.1, 0.3])
    composed = rv.compose(turn, rotation)
    assert np.allclose(_matrix(composed), _matrix(turn) @ _matrix(rotation), atol=1e-12)
    assert np.allclose(rv.compose((0, 0, 0.2), (0, 0, 0.3)), (0, 0, 0.5))
