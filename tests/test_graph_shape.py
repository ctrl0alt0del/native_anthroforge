"""Shape-stage surface (specification §6.2): the smoothed, reduced rest surface binds to the built
graph through its source working vertices and follows control edits."""

import time

import numpy as np
import pytest

from anthroforge.application import graph_shape
from anthroforge.native import bone_graph, bone_mesh, bone_skin, skeleton
from anthroforge.native.mesh import GeometryEngine
from tests.test_graph_mirroring import _bone
from tests.test_native_bone_mesh import _mesh


@pytest.fixture(scope="module")
def engine():
    return GeometryEngine()


@pytest.fixture(scope="module")
def bone(engine):
    vertices, triangles = _bone(engine)
    raw = skeleton.extract(engine, vertices, triangles)
    graph = bone_graph.PreparedGraph(engine, raw, vertices, triangles).build(0.0)
    return _mesh(engine, vertices, triangles), graph


def test_rest_surface_is_reduced_closed_and_sourced(bone):
    working, _ = bone
    settings = graph_shape.SurfaceSettings(faces=1200, smooth=12)
    surface = graph_shape.rest_surface(working, settings)
    assert len(surface.triangles) <= 1200
    assert len(surface.sources) == len(surface.vertices)
    assert surface.sources.min() >= 0 and surface.sources.max() < working.counts[0]
    mesh = _mesh(working.engine, surface.vertices, surface.triangles)
    assert bone_mesh.check(mesh).closed_manifold
    vertices = working.array(0)
    gap = np.linalg.norm(surface.vertices - vertices[surface.sources], axis=1)
    corners = vertices[working.array(3)]
    edges = np.linalg.norm(corners - np.roll(corners, 1, axis=1), axis=2)
    assert gap.max() < edges.max()  # A corner of the triangle nearest each surface vertex.


def test_smoothing_settings_are_validated(bone):
    working, _ = bone
    with pytest.raises(ValueError):
        bone_mesh.surface(working, 3, 0)
    with pytest.raises(ValueError):
        bone_mesh.surface(working, 100, -1)


def test_the_bound_surface_follows_control_edits(bone):
    working, graph = bone
    surface = graph_shape.rest_surface(working, graph_shape.SurfaceSettings())
    binding = graph_shape.bind(graph, surface)
    controls = bone_skin.rest_controls(len(graph.arrays["control_kind"]))
    assert np.allclose(binding.deform(controls), surface.vertices, atol=1e-9)
    controls[:, :3] = (0.0, 0.0, 0.25)
    started = time.perf_counter()
    moved = binding.deform(controls)
    elapsed = time.perf_counter() - started
    assert np.allclose(moved - surface.vertices, (0.0, 0.0, 0.25), atol=1e-9)
    assert elapsed < 0.05
