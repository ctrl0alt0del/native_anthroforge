import numpy as np
import pytest

from anthroforge.application.guide_landmarks import transport_material_direction
from anthroforge.native import guide_recovery


def mesh(engine, heights, split=False):
    vertices, faces = [], []
    for height in heights:
        start = len(vertices)
        vertices.extend([[0, 0, height], [1, 0, height], [0, 1, height]])
        if split:
            vertices.append([0.25, 0.25, height])
        local = [[0, 1, 3], [1, 2, 3], [2, 0, 3]] if split else [[0, 1, 2]]
        faces.extend(np.asarray(local) + start)
    faces = np.asarray(faces)
    return engine.create_mesh(vertices, faces.ravel(), np.arange(0, faces.size + 1, 3))


def locate(target, mask, position):
    index, bary = guide_recovery.locate(target, mask, position, [0, 0, 1], 1.0, 0)
    return bary @ target.array(0)[target.array(3)[index]]


def test_barycentric_point_survives_split_on_same_material(session):
    target = mesh(session.engine, [0], split=True)
    point = [0.23, 0.33, 0.0]
    np.testing.assert_allclose(locate(target, [1, 1, 1], point), point)


def test_nearby_parallel_sheets_require_provenance_or_repair(session):
    target = mesh(session.engine, [0.02, -0.02], split=True)
    point = [0.23, 0.33, 0.0]
    with pytest.raises(ValueError, match="Multiple nearby guide sheets"):
        locate(target, [1]*6, point)
    np.testing.assert_allclose(locate(target, [0,0,0,1,1,1], point), [*point[:2], -0.02])


@pytest.mark.parametrize("corner", (0, 1, 2))
def test_recovered_material_direction_is_independent_of_destination_edge(corner):
    # Shortest rotation of +30 degrees about Y takes the original XY plane onto the new face.
    angle = np.pi / 6
    c, s = np.cos(angle), np.sin(angle)
    rotated = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    reference = np.array([[0., 0., 0.], [2., 0., 0.], [0., 1., 0.]])
    tri = np.roll(reference @ rotated.T, corner, axis=0)
    frame = np.eye(4)
    frame[:3, 0] = (tri[1] - tri[0]) / np.linalg.norm(tri[1] - tri[0])
    frame[:3, 2] = rotated[:, 2]
    frame[:3, 3] = [1, 2, 3]
    transport_material_direction(frame, reference)
    np.testing.assert_allclose(frame[:3, :3], rotated, atol=1e-14)
    np.testing.assert_array_equal(frame[:3, 3], [1, 2, 3])
