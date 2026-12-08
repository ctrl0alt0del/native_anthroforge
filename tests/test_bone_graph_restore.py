"""Restoring built graphs from their arrays (specification §8): a saved graph opens as the same
graph, skins and turns exactly as the original, and damaged arrays are refused."""

import numpy as np
import pytest

from anthroforge.application import graph_mirroring as mirroring
from anthroforge.native import bone_graph, bone_skin, skeleton
from anthroforge.native.mesh import GeometryEngine
from tests.test_graph_mirroring import PLANE, SOURCE, _bone


@pytest.fixture(scope="module")
def engine():
    return GeometryEngine()


@pytest.fixture(scope="module")
def saved(engine):
    """A mirrored graph with a mirrored rest move, as a file stores it, and its mesh."""
    vertices, triangles = _bone(engine)
    raw = skeleton.extract(engine, vertices, triangles)
    prepared = bone_graph.PreparedGraph(engine, raw, vertices, triangles)
    graph = prepared.mirrored((*PLANE.point, *PLANE.normal), SOURCE)
    built = graph.build(0.0)
    twins, points = built.control_twins(), built.arrays["control_points"].reshape(-1, 3)
    control = int(np.flatnonzero(built.arrays["control_kind"] == 2)[0])
    move = (graph, 0.0, bone_graph.Rules(), PLANE, twins, control, points[control] + 0.1)
    built = graph.build(0.0, mirroring.mirrored_rest_move(*move))
    return built, (vertices, triangles)


def test_a_restored_graph_has_the_same_arrays_and_twins(engine, saved):
    built, mesh = saved
    restored = bone_graph.restore(engine, built.arrays, mesh, built.control_twins())
    assert restored.arrays.keys() == built.arrays.keys()
    for name, values in built.arrays.items():
        assert np.array_equal(restored.arrays[name], values), name
    assert np.array_equal(restored.control_twins(), built.control_twins())


def test_a_restored_graph_skins_and_turns_exactly_as_the_original(engine, saved):
    built, mesh = saved
    restored = bone_graph.restore(engine, built.arrays, mesh, built.control_twins())
    controls = bone_skin.rest_controls(len(built.arrays["control_kind"]))
    controls[3] = (0.1, 0.0, 0.2, 0.0, 0.3, 0.0, 1.2, 1.1, 0.9)
    original, copy = (
        bone_skin.Binding(g, mesh[0], np.arange(len(mesh[0]))) for g in (built, restored)
    )
    assert np.array_equal(copy.deform(controls), original.deform(controls))
    assert np.array_equal(copy.axes(), original.axes())
    turned = (bone_skin.fk_rotate(g, controls, 3, (0.0, 0.0, 0.4)) for g in (built, restored))
    assert np.array_equal(*turned)


def test_damaged_arrays_and_another_mesh_are_refused(engine, saved):
    built, (vertices, triangles) = saved
    damaged = dict(built.arrays, branch_keys=built.arrays["branch_keys"] + 1000)
    with pytest.raises(ValueError, match="branch key"):
        bone_graph.restore(engine, damaged, (vertices, triangles))
    with pytest.raises(ValueError, match="shape"):
        bone_graph.restore(
            engine, dict(built.arrays, samples=built.arrays["samples"][1:]), (vertices, triangles)
        )
    with pytest.raises(ValueError, match="working mesh"):
        bone_graph.restore(engine, built.arrays, (vertices[:-1], triangles[:10]))
    with pytest.raises(ValueError, match="twin"):
        bone_graph.restore(engine, built.arrays, (vertices, triangles), [0])
