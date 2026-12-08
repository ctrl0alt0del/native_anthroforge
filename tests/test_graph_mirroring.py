"""Graph mirroring (specification §5.3): a mirrored graph is built in twin pairs from the source
side and the midline, stays exactly symmetric and connected at every detail level, and mirrored
editing writes each twin with the reflected value."""

import numpy as np
import pytest
from skimage.measure import marching_cubes

from anthroforge.application import graph_mirroring as mirroring
from anthroforge.native import bone_graph, bone_mesh, skeleton
from anthroforge.native.bone_mirror import Plane
from anthroforge.native.mesh import GeometryEngine
from tests.test_native_bone_mesh import _mesh

PLANE = Plane((0.0, 0.0, 0.0), (1.0, 0.0, 0.0))
SOURCE = -1  # The clean side; the positive side carries a stub that mirroring must drop.
SEGMENTS = [  # Start, end and radius of the capsules whose union is the bone.
    ((0, 0, -2), (0, 0, 2), 1.0),
    ((0, 0, 1), (-3, 0, 2.5), 0.5),
    ((0, 0, 1), (3, 0, 2.5), 0.5),
    ((0, 0, -1.5), (-2.5, 0, -3), 0.45),
    ((0, 0, -1.5), (2.5, 0, -3), 0.45),
    ((0.8, 0, 0), (2.2, 1.2, 0.2), 0.35),
]


@pytest.fixture(scope="module")
def engine():
    return GeometryEngine()


@pytest.fixture(scope="module")
def graph(engine):
    vertices, triangles = _bone(engine)
    raw = skeleton.extract(engine, vertices, triangles)
    prepared = bone_graph.PreparedGraph(engine, raw, vertices, triangles)
    return prepared.mirrored((*PLANE.point, *PLANE.normal), SOURCE)


def test_every_detail_level_is_symmetric_and_connected(graph):
    twins = graph.twins()
    alive = twins >= 0
    assert np.array_equal(twins[twins[alive]], np.flatnonzero(alive))
    order = graph.order()
    for threshold in (0.0, *order.scores[order.scores > 0][::3], 1e9):
        built = graph.build(float(threshold))
        _assert_symmetric(built)
        assert _components(built) == 1


def test_mirroring_drops_the_far_side_and_keeps_rules_valid(graph):
    built = graph.build(0.0)
    points = built.arrays["control_points"].reshape(-1, 3)
    assert not np.any((points[:, 1] > 0.6) & (points[:, 0] > 0.5))  # The stub is gone.
    owners = graph.vertex_nodes()
    assert np.all(owners >= 0) and np.all(graph.twins()[owners] >= 0)


def test_rules_and_rest_moves_apply_to_both_twins(graph):
    built = graph.build(0.0)
    twins, kinds = built.control_twins(), built.arrays["control_kind"]
    points = built.arrays["control_points"].reshape(-1, 3)
    control = int(np.flatnonzero((twins != np.arange(len(twins))) & (kinds != 0))[0])
    target = points[control] + (0.0, 0.1, 0.2)
    move = (graph, 0.0)
    rules = mirroring.mirrored_rest_move(*move, bone_graph.Rules(), PLANE, twins, control, target)
    moved = graph.build(0.0, rules)
    moved_points = moved.arrays["control_points"].reshape(-1, 3)
    assert np.allclose(moved_points[control], target, atol=1e-12)
    reflected = mirroring.reflect_point(PLANE, target)
    assert np.allclose(moved_points[twins[control]], reflected, atol=1e-12)
    _assert_symmetric(moved)
    midline = int(np.flatnonzero((twins == np.arange(len(twins))) & (kinds != 0))[0])
    rules = mirroring.mirrored_rest_move(*move, rules, PLANE, twins, midline, points[midline] + 0.1)
    midline_point = graph.build(0.0, rules).arrays["control_points"].reshape(-1, 3)[midline]
    assert abs(midline_point[0]) < 1e-12


def test_removing_one_branch_removes_its_twin(graph):
    built = graph.build(0.0)
    offsets = built.arrays["path_offsets"]
    leaf = int(np.flatnonzero(built.arrays["branch_kind"] == 0)[0])
    node = int(built.arrays["paths"][offsets[leaf] + 1])
    rules = mirroring.mirrored_rules(bone_graph.Rules(suppress=(node,)), graph.twins())
    assert set(rules.suppress) == {node, int(graph.twins()[node])}
    pruned = graph.build(0.0, rules)
    assert not set(rules.suppress) & set(pruned.arrays["paths"].tolist())
    _assert_symmetric(pruned)


def test_shape_edits_write_the_reflected_twin_and_keep_the_midline_symmetric():
    twins = np.array([1, 0, 2])
    before = np.tile([0.0, 0, 0, 0, 0, 0, 1, 1, 1], (3, 1))
    after = before.copy()
    after[0, :6] = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)
    after[0, 6:] = (1.1, 0.9, 1.2)
    after[2, :6] = (0.5, 0.2, 0.3, 0.4, 0.5, 0.6)
    values = mirroring.symmetrize(PLANE, twins, before, after)
    assert np.allclose(values[1], [-0.1, 0.2, 0.3, 0.4, -0.5, -0.6, 1.1, 0.9, 1.2])
    assert np.allclose(values[2], [0.0, 0.2, 0.3, 0.4, 0.0, 0.0, 1.0, 1.0, 1.0])
    assert np.allclose(mirroring.reflect_row(PLANE, values[1]), values[0])


def _assert_symmetric(built):
    twins = built.control_twins()
    assert np.all(twins >= 0) and np.array_equal(twins[twins], np.arange(len(twins)))
    points = built.arrays["control_points"].reshape(-1, 3)
    reflected = np.array([mirroring.reflect_point(PLANE, p) for p in points])
    assert np.max(np.abs(reflected - points[twins])) < 1e-12
    offsets, samples = built.arrays["sample_offsets"], built.arrays["samples"].reshape(-1, 3)
    branches = [samples[offsets[b] : offsets[b + 1]] for b in range(len(offsets) - 1)]
    for branch in branches:
        mirror = np.array([mirroring.reflect_point(PLANE, p) for p in branch])
        assert any(_same(mirror, other) for other in branches)


def _same(a, b):
    if a.shape != b.shape:
        return False
    return bool(np.max(np.abs(a - b)) < 1e-12 or np.max(np.abs(a[::-1] - b)) < 1e-12)


def _components(built):
    keys = built.arrays["branch_keys"].reshape(-1, 2)
    parent = list(range(len(built.arrays["key_nodes"])))

    def find(v):
        while parent[v] != v:
            v = parent[v]
        return v

    for a, z in keys:
        parent[find(int(a))] = find(int(z))
    return len({find(v) for v in range(len(parent))})


def _bone(engine):
    axis = np.arange(-4.2, 4.2, 0.12)
    x, y, z = np.meshgrid(axis, axis[np.abs(axis) < 2.2], axis, indexing="ij")
    field = np.min([_capsule(x, y, z, *segment) for segment in SEGMENTS], axis=0)
    vertices, triangles, _, _ = marching_cubes(field, 0.0, spacing=(0.12, 0.12, 0.12))
    vertices += (axis[0], axis[np.abs(axis) < 2.2][0], axis[0])
    corners = vertices[triangles]
    edges = corners[:, 1:] - corners[:, :1]
    area = np.linalg.norm(np.cross(edges[:, 0], edges[:, 1]), axis=1)
    triangles = triangles[area > 1e-9]  # Marching cubes leaves zero-area slivers.
    repaired, _ = bone_mesh.repair(_mesh(engine, vertices, triangles))
    working, report = bone_mesh.reduce(repaired, 3000)
    assert report.closed_manifold
    return working.array(0).copy(), working.array(3).copy()


def _capsule(x, y, z, start, end, radius):
    a, d = np.asarray(start, float), np.subtract(end, start, dtype=float)
    offset = np.stack([x - a[0], y - a[1], z - a[2]], axis=-1)
    t = np.clip(offset @ d / d.dot(d), 0, 1)
    return np.linalg.norm(offset - t[..., None] * d, axis=-1) - radius
