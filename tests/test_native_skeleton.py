"""Mean Curvature Skeleton binding: a closed capsule reduces to an axial chain."""

import numpy as np
import pytest

from anthroforge.native import skeleton
from anthroforge.native.mesh import GeometryEngine


def capsule(rings: int = 24, sides: int = 20, height: float = 10.0, radius: float = 1.5):
    t = np.linspace(0.0, 1.0, rings)[:, None]
    angle = 2 * np.pi * np.arange(sides)[None, :] / sides
    r = radius * np.sin(np.pi * (0.15 + 0.7 * t))
    rings_xyz = np.stack(np.broadcast_arrays(r * np.cos(angle), r * np.sin(angle), height * t), -1)
    poles = [[0.0, 0.0, -0.2 * radius], [0.0, 0.0, height + 0.2 * radius]]
    vertices = np.vstack([rings_xyz.reshape(-1, 3), poles])
    return vertices, np.array(list(_triangles(rings, sides)), dtype=np.int64)


def _triangles(rings: int, sides: int):
    bottom, top = rings * sides, rings * sides + 1
    for i in range(rings - 1):
        for j in range(sides):
            a, b = i * sides + j, i * sides + (j + 1) % sides
            yield from ((a, b, b + sides), (a, b + sides, a + sides))
    for j in range(sides):
        last = (rings - 1) * sides
        yield (j + 1) % sides, j, bottom
        yield last + j, last + (j + 1) % sides, top


def test_capsule_skeleton_is_an_axial_tree_owning_every_vertex():
    vertices, triangles = capsule()
    graph = skeleton.extract(GeometryEngine(), vertices, triangles)
    assert graph.version == 1 and graph.iterations > 0 and 0 < graph.area_ratio < 0.1
    assert len(graph.edges) == len(graph.nodes) - 1
    assert np.hypot(graph.nodes[:, 0], graph.nodes[:, 1]).max() < 0.15
    assert sorted(graph.correspondence.tolist()) == list(range(len(vertices)))
    assert graph.absorbed(0).size == graph.offsets[1] - graph.offsets[0]


def test_skeleton_is_deterministic_and_keeps_inputs():
    vertices, triangles = capsule()
    before = vertices.copy()
    engine = GeometryEngine()
    first, second = (skeleton.extract(engine, vertices, triangles) for _ in range(2))
    assert np.array_equal(first.nodes, second.nodes) and np.array_equal(first.edges, second.edges)
    assert np.array_equal(vertices, before)


def test_open_or_inverted_meshes_are_rejected():
    vertices, triangles = capsule()
    with pytest.raises(ValueError, match="not closed"):
        skeleton.extract(GeometryEngine(), vertices, triangles[:-1])
    with pytest.raises(ValueError, match="face outward"):
        skeleton.extract(GeometryEngine(), vertices, triangles[:, ::-1])


def test_settings_reach_the_flow():
    engine = GeometryEngine()
    settings = skeleton.default_settings(engine)
    assert settings.max_iterations == 300 and settings.medial_weight == pytest.approx(0.2)
    settings.max_iterations = 2
    vertices, triangles = capsule()
    assert skeleton.extract(engine, vertices, triangles, settings).iterations == 2
