"""Material traces cross face interiors and reject disconnected guide islands."""

from dataclasses import replace
from time import perf_counter

import numpy as np
import pytest

from anthroforge.core.construction import Curve, CurvePoint
from anthroforge.core.curve_engines import GeodesicSettings
from anthroforge.core.entities import IDENTITY
from anthroforge.native import paths
from anthroforge.native.guided_paths import evaluate


def surface(engine, islands=False):
    vertices = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
    faces = np.array([[0, 1, 2], [0, 2, 3]])
    if islands:
        vertices = np.vstack([vertices, vertices + [0, 0, 2]])
        faces = np.vstack([faces, faces + 4])
    return engine.create_mesh(vertices, faces.ravel(), np.arange(0, faces.size + 1, 3))


def landmarks(*positions):
    points = tuple(CurvePoint(position=p) for p in positions)
    return Curve(name="Guide path", points=points, engine_settings=GeodesicSettings())


def square_tube(engine):
    ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    xyz = [(x, y, z) for z in (-1, 1) for x, y in ring]
    quads = [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    return engine.create_mesh(xyz, np.array(quads).ravel(), np.arange(0, 17, 4))


def test_equally_short_previous_guide_route_survives_tie(session):
    mesh = square_tube(session.engine)
    curve = landmarks((-1, 0, 0), (1, 0, 0))
    direct, _ = evaluate(mesh, IDENTITY, curve)
    side = -np.sign(direct.array()[:, 1].sum())
    waypoint = landmarks((-1, 0, 0), (0, side, 0), (1, 0, 0))
    alternate, _ = evaluate(mesh, IDENTITY, waypoint)
    previous = paths.restore(session.engine, alternate.array(), alternate.array(1) / 2, False)
    selected, faces = evaluate(mesh, IDENTITY, curve, previous=previous)
    assert np.sign(selected.array()[:, 1].sum()) == side and len(faces) == selected.count - 1
    length = np.linalg.norm(np.diff(selected.array()[:, :3], axis=0), axis=1).sum()
    assert length == pytest.approx(4.0)


def test_guide_path_crosses_face_interiors(session):
    mesh = surface(session.engine)
    curve = landmarks((0.75, 0.25, 0.1), (0.25, 0.75, 0.2))
    path, faces = evaluate(mesh, IDENTITY, curve)
    np.testing.assert_allclose(
        path.array()[:, :3], [[0.75, 0.25, 0], [0.5, 0.5, 0], [0.25, 0.75, 0]]
    )
    np.testing.assert_array_equal(faces, [0, 1])
    assert not faces.flags.writeable


def test_disconnected_landmarks_identify_broken_segment(session):
    mesh = surface(session.engine, islands=True)
    curve = landmarks((0.5, 0.25, 0), (0.5, 0.25, 2))
    with pytest.raises(ValueError, match="Disconnected guide at landmark 2"):
        evaluate(mesh, IDENTITY, curve)


def test_guided_path_accepts_same_face_and_per_use_frame(session):
    mesh = surface(session.engine)
    curve = landmarks((1.7, 0.1, 0), (1.6, 0.2, 0))
    frame = np.eye(4)
    frame[0, 3] = -1
    path, faces = evaluate(mesh, frame, replace(curve, name="Placed"))
    np.testing.assert_array_equal(faces, [0])
    np.testing.assert_allclose(path.array()[:, :3], [x.position for x in curve.points])


def planar_grid(engine, side=48):
    xy = np.indices((side + 1, side + 1)).reshape(2, -1).T
    vertices = np.column_stack((xy, np.zeros(len(xy))))
    ids = np.arange(len(vertices)).reshape(side + 1, side + 1)
    first = ids[:-1, :-1].ravel()
    last = first + side + 2
    faces = np.vstack(
        (
            np.column_stack((first, first + 1, last)),
            np.column_stack((first, last, first + side + 1)),
        )
    )
    return engine.create_mesh(vertices, faces.ravel(), np.arange(0, faces.size + 1, 3))


def timed_guide_path(mesh, curve):
    start = perf_counter()
    path, faces = evaluate(mesh, IDENTITY, curve)
    elapsed = perf_counter() - start
    points = path.array()[:, :3]
    distance = np.linalg.norm(np.diff(points, axis=0), axis=1).sum()
    expected = np.linalg.norm(np.subtract(curve.points[-1].position, curve.points[0].position))
    assert distance == pytest.approx(expected) and len(faces) == len(points) - 1
    return elapsed


def test_nearby_guide_path_stops_before_traversing_distant_surface(session):
    mesh = planar_grid(session.engine)
    near = landmarks((0.2, 0.3, 0), (1.2, 1.3, 0))
    far = landmarks((0.2, 0.3, 0), (47.2, 47.3, 0))
    timed_guide_path(mesh, near)
    timed_guide_path(mesh, far)
    samples = [(timed_guide_path(mesh, near), timed_guide_path(mesh, far)) for _ in range(5)]
    nearby, distant = np.median(samples, axis=0)
    assert nearby < distant / 4, (
        f"Near path {nearby:.6f}s traversed the guide like far path {distant:.6f}s"
    )
