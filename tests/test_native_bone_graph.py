"""Graph stage and graph skinning bindings: a capsule builds one branch that carries its surface;
FK turns the part of the graph downstream of a control and is refused inside loops; a slid handle
stays on its branch between its neighbours and leaves every other control in place."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.native import bone_graph, bone_skin, skeleton
from anthroforge.native.mesh import GeometryEngine
from tests.test_native_skeleton import capsule

HEIGHT = 10.0


def _build(vertices, triangles):
    engine = GeometryEngine()
    raw = skeleton.extract(engine, vertices, triangles)
    prepared = bone_graph.PreparedGraph(engine, raw, vertices, triangles)
    return prepared, prepared.build(3.0), vertices


@pytest.fixture(scope="module")
def built():
    return _build(*capsule(height=HEIGHT))


@pytest.fixture(scope="module")
def flat():
    """A capsule 1.5 times as wide along x as along y."""
    vertices, triangles = capsule(height=HEIGHT)
    return _build(vertices * (1.5, 1.0, 1.0), triangles)


@pytest.fixture(scope="module")
def ring():
    """A torus: its graph is a loop with short spurs."""
    return _build(*_torus())


def test_capsule_builds_one_axial_branch_with_end_keys(built):
    prepared, graph, vertices = built
    arrays = graph.arrays
    assert len(arrays["branch_keys"]) == 1 and len(arrays["key_nodes"]) == 2
    assert arrays["sample_offsets"][-1] == len(arrays["samples"]) > 2
    assert arrays["branch_length"][0] == pytest.approx(arrays["arc"][-1])
    assert 0.6 * HEIGHT < arrays["branch_length"][0] < 1.2 * HEIGHT
    np.testing.assert_allclose(np.linalg.norm(arrays["tangents"], axis=1), 1.0)
    assert arrays["control_kind"][:2].tolist() == [0, 0]  # End keys come first.
    assert np.array_equal(arrays["vertex_nodes"], prepared.vertex_nodes())
    assert len(arrays["vertex_nodes"]) == len(vertices)


def test_pruning_order_and_rules_reach_the_build(built):
    prepared, graph, _ = built
    order = prepared.order()
    assert len(order.scores) == len(order.branches) and order.min <= order.start <= order.max
    spaced = prepared.build(3.0, bone_graph.Rules(control_spacing=0.03))
    assert len(spaced.arrays["control_kind"]) > len(graph.arrays["control_kind"])
    with pytest.raises(ValueError, match="rules"):
        prepared.build(3.0, bone_graph.Rules(step=0.0))


def test_rest_controls_reproduce_the_surface(built):
    _, graph, vertices = built
    binding = bone_skin.Binding(graph, vertices, np.arange(len(vertices)))
    branch, arc = binding.anchors()
    assert set(branch.tolist()) == {0} and arc.min() >= 0
    rest = _controls(graph)
    np.testing.assert_allclose(binding.deform(rest), vertices, atol=1e-9)


def test_uniform_displacement_translates_and_scale_widens(built):
    _, graph, vertices = built
    binding = bone_skin.Binding(graph, vertices, np.arange(len(vertices)))
    moved = _controls(graph, displacement=(1.0, -2.0, 0.5))
    np.testing.assert_allclose(binding.deform(moved), vertices + (1.0, -2.0, 0.5), atol=1e-9)
    middle = np.abs(vertices[:, 2] - HEIGHT / 2) < HEIGHT / 5
    wide = binding.deform(_controls(graph, scale=2.0))
    ratio = np.hypot(*wide[middle, :2].T) / np.hypot(*vertices[middle, :2].T)
    assert np.all((ratio > 1.8) & (ratio < 2.2))


def test_the_surface_follows_a_control_however_far_it_moves(built):
    """The section at a handle moved twice the radius away moves with it, keeping it inside."""
    _, graph, vertices = built
    binding = bone_skin.Binding(graph, vertices, np.arange(len(vertices)))
    _, arc = binding.anchors()
    handle, points = _middle_handle(graph), graph.arrays["control_points"]
    gap = np.abs(arc - _neighbour_arcs(graph, handle)[1])
    section, triangles = gap <= gap.min() + 1e-6, capsule(height=HEIGHT)[1]
    for move in (np.array([3.0, 0.0, 0.0]), np.array([0.0, 2.5, 1.0])):
        controls = _controls(graph)
        controls[handle, :3] = move
        moved = binding.deform(controls)
        shift = moved[section].mean(axis=0) - vertices[section].mean(axis=0)
        assert shift @ move / (move @ move) > 0.85
        assert _winding(points[handle] + move, moved, triangles) > 0.5


def test_skinning_is_deterministic_and_validated(built):
    _, graph, vertices = built
    before = vertices.copy()
    first, second = (bone_skin.Binding(graph, vertices, np.arange(len(vertices))) for _ in "ab")
    moved = _controls(graph, displacement=(0.0, 0.0, 1.0))
    assert np.array_equal(first.deform(moved), second.deform(moved))
    assert np.array_equal(vertices, before)
    with pytest.raises(ValueError, match="One value per graph control"):
        first.deform(moved[:-1])
    with pytest.raises(ValueError, match="source vertex"):
        bone_skin.Binding(graph, vertices, np.arange(3))
    with pytest.raises(ValueError, match="positive"):
        first.deform(_controls(graph, width=0.0))


def test_node_frames_follow_the_cross_section(flat):
    _, graph, vertices = flat
    binding = bone_skin.Binding(graph, vertices, np.arange(len(vertices)))
    axes = binding.axes()
    np.testing.assert_allclose(np.linalg.norm(axes, axis=2), 1.0)
    middle = graph.arrays["control_kind"] == 2
    assert middle.any()
    assert np.all(np.abs(axes[:, 2, 1]) > 0.99)  # Thickness along the narrow y direction.
    assert np.all(np.abs(axes[middle, 1, 0]) > 0.95)  # Width along x where the axis is straight.
    np.testing.assert_allclose(
        np.einsum("cij,ckj->cik", axes, axes), np.eye(3)[None].repeat(len(axes), 0), atol=1e-9
    )


def test_width_and_thickness_scale_along_the_node_frame(flat):
    _, graph, vertices = flat
    binding = bone_skin.Binding(graph, vertices, np.arange(len(vertices)))
    middle = np.abs(vertices[:, 2] - HEIGHT / 2) < HEIGHT / 5
    wide = binding.deform(_controls(graph, width=1.5))
    thick = binding.deform(_controls(graph, thickness=0.5))
    extent = np.ptp(vertices[middle], axis=0)
    np.testing.assert_allclose(np.ptp(wide[middle], axis=0)[:2] / extent[:2], (1.5, 1.0), atol=0.05)
    np.testing.assert_allclose(
        np.ptp(thick[middle], axis=0)[:2] / extent[:2], (1.0, 0.5), atol=0.05
    )
    both = binding.deform(_controls(graph, scale=2.0, width=1.5))
    np.testing.assert_allclose(np.ptp(both[middle], axis=0)[:2] / extent[:2], (3.0, 2.0), atol=0.1)


def test_rotation_turns_the_cross_section_about_the_deformed_axis(built):
    _, graph, vertices = built
    binding = bone_skin.Binding(graph, vertices, np.arange(len(vertices)))
    turned = binding.deform(_controls(graph, rotation=(0.0, 0.0, np.pi / 2)))
    np.testing.assert_allclose(turned[:, 2], vertices[:, 2], atol=1e-9)
    middle = np.abs(vertices[:, 2] - HEIGHT / 2) < HEIGHT / 5
    np.testing.assert_allclose(turned[middle, 0], -vertices[middle, 1], atol=0.3)
    np.testing.assert_allclose(turned[middle, 1], vertices[middle, 0], atol=0.3)


def test_fk_root_is_the_control_at_the_graph_centre(built):
    _, graph, _ = built
    points, kinds = graph.arrays["control_points"], graph.arrays["control_kind"]
    root = bone_skin.fk_root(graph)
    spacing = np.diff(np.sort(points[:, 2])).max()
    assert kinds[root] == 2 and abs(points[root, 2] - points[kinds == 0, 2].mean()) <= spacing / 2
    assert not bone_skin.in_loop(graph).any()


def test_fk_rotation_carries_the_downstream_part_rigidly(built):
    _, graph, vertices = built
    binding, rest = bone_skin.Binding(graph, vertices, np.arange(len(vertices))), _controls(graph)
    points, control = graph.arrays["control_points"], bone_skin.fk_root(graph) - 2
    turned = bone_skin.fk_rotate(graph, rest, control, (np.pi / 3, 0.0, 0.0))
    upstream = points[:, 2] > points[control, 2]
    assert np.array_equal(turned[upstream], rest[upstream])
    assert np.array_equal(turned[control, :3], rest[control, :3])
    shape, pivot = binding.deform(turned), points[control]
    rigid = (vertices - pivot) @ _rotation_x(np.pi / 3).T + pivot
    down, up = vertices[:, 2] < pivot[2] - 1.5, vertices[:, 2] > pivot[2] + 1.5
    np.testing.assert_allclose(shape[down], rigid[down], atol=0.05)
    np.testing.assert_allclose(shape[up], vertices[up], atol=0.02)


def test_fk_at_a_free_end_rotates_only_that_end(built):
    _, graph, _ = built
    rest, rotation = _controls(graph), (0.0, 0.4, 0.0)
    turned = bone_skin.fk_rotate(graph, rest, 0, rotation)
    np.testing.assert_allclose(turned[0, 3:6], rotation, atol=1e-12)
    assert np.array_equal(np.delete(turned, 0, 0), np.delete(rest, 0, 0))


def test_fk_is_refused_inside_loops_and_validated(ring, built):
    _, graph, _ = ring
    loop, rest = bone_skin.in_loop(graph), _controls(graph)
    assert loop.any() and not loop.all()
    with pytest.raises(ValueError, match="inside a loop"):
        bone_skin.fk_rotate(graph, rest, int(np.flatnonzero(loop)[0]), (0.0, 0.0, 0.3))
    spur = int(np.flatnonzero(~loop)[0])
    assert not np.array_equal(bone_skin.fk_rotate(graph, rest, spur, (0.0, 0.0, 0.3)), rest)
    _, capsule_graph, _ = built
    with pytest.raises(ValueError, match="out of range"):
        bone_skin.fk_rotate(capsule_graph, _controls(capsule_graph), 999, (0.0, 0.0, 0.3))


def test_a_slid_handle_stays_on_its_branch_and_keeps_the_rest_surface(built):
    """A handle slides to the point of its branch nearest the target: the branch, every other
    control and the rest surface stay exactly."""
    prepared, graph, vertices = built
    handle, points = _middle_handle(graph), graph.arrays["control_points"]
    rules = prepared.slide(3.0, bone_graph.DEFAULT_RULES, handle, points[handle] + (0.6, 0, 0.3))
    slid = prepared.build(3.0, rules)
    after = slid.arrays["control_points"]
    assert np.array_equal(slid.arrays["samples"], graph.arrays["samples"])
    assert after[handle][2] - points[handle][2] == pytest.approx(0.3, abs=0.03)
    assert np.linalg.norm(after[handle][:2] - points[handle][:2]) < 0.05
    assert np.array_equal(np.delete(after, handle, 0), np.delete(points, handle, 0))
    binding = bone_skin.Binding(slid, vertices, np.arange(len(vertices)))
    np.testing.assert_allclose(binding.deform(_controls(slid)), vertices, atol=1e-9)


def test_a_slide_stops_before_the_neighbours_and_replaces_the_last(built):
    prepared, graph, _ = built
    handle, points = _middle_handle(graph), graph.arrays["control_points"]
    rules = prepared.slide(3.0, bone_graph.DEFAULT_RULES, handle, points[handle] + (0, 0, 0.3))
    again = prepared.slide(3.0, rules, handle, points[handle] + (0.0, 0.0, 1e3))
    assert len(again.slides) == 1 and again.slides[0][1] == rules.slides[0][1]
    low, at, high = _neighbour_arcs(prepared.build(3.0, again), handle)
    assert low < at < high and at > _neighbour_arcs(graph, handle)[1]


def test_slides_survive_other_detail_settings(built):
    """A slide is kept on graph edges, so a build with other control spacing still pins the
    handle nearest the slide's home to the slid point."""
    prepared, graph, _ = built
    handle, points = _middle_handle(graph), graph.arrays["control_points"]
    rules = prepared.slide(3.0, bone_graph.DEFAULT_RULES, handle, points[handle] + (0, 0, 0.3))
    slid = prepared.build(3.0, rules).arrays["control_points"][handle]
    coarse = bone_graph.Rules(control_spacing=0.15)
    other = prepared.build(3.0, replace(coarse, slides=rules.slides)).arrays["control_points"]
    assert np.linalg.norm(other - slid, axis=1).min() < 1e-9
    plain = prepared.build(3.0, coarse).arrays["control_points"]
    assert np.linalg.norm(plain - slid, axis=1).min() > 1e-3


def test_junctions_and_ends_do_not_slide(ring, built):
    prepared, graph, _ = ring
    junction = int(np.flatnonzero(graph.arrays["control_kind"] == 1)[0])
    target = graph.arrays["control_points"][junction] + (0.0, 0.0, 0.5)
    with pytest.raises(ValueError, match="Only handles slide"):
        prepared.slide(3.0, bone_graph.DEFAULT_RULES, junction, target)
    capsule_prepared, _, _ = built
    with pytest.raises(ValueError, match="Only handles slide"):
        capsule_prepared.slide(3.0, bone_graph.DEFAULT_RULES, 0, (0.0, 0.0, 0.0))


def _middle_handle(graph):
    handles = np.flatnonzero(graph.arrays["control_kind"] == 2)
    return int(handles[len(handles) // 2])


def _neighbour_arcs(graph, control):
    """Arc lengths of the control and its neighbours along its branch."""
    arrays = graph.arrays
    branch = arrays["control_owner"][control]
    first, last = arrays["control_offsets"][branch : branch + 2]
    ids, arcs = arrays["control_ids"][first:last], arrays["control_arc"][first:last]
    j = int(np.flatnonzero(ids == control)[0])
    return arcs[j - 1 : j + 2]


def _winding(point, vertices, triangles):
    a, b, c = (vertices[triangles[:, i]] - point for i in range(3))
    la, lb, lc = (np.linalg.norm(x, axis=1) for x in (a, b, c))
    det = np.einsum("ij,ij->i", a, np.cross(b, c))
    dots = np.einsum("ij,ij->i", a, b) * lc + np.einsum("ij,ij->i", b, c) * la
    den = la * lb * lc + dots + np.einsum("ij,ij->i", c, a) * lb
    return np.arctan2(det, den).sum() / (2 * np.pi)


def _rotation_x(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def _torus(major=5.0, minor=1.5, around=48, across=16):
    u, w = np.meshgrid(*(2 * np.pi * np.arange(n) / n for n in (around, across)), indexing="ij")
    radius = major + minor * np.cos(w)
    vertices = np.stack([radius * np.cos(u), radius * np.sin(u), minor * np.sin(w)], -1)
    vertices = vertices.reshape(-1, 3)
    i, j = np.meshgrid(np.arange(around), np.arange(across), indexing="ij")
    a, b = i * across + j, (i + 1) % around * across + j
    c, d = (i + 1) % around * across + (j + 1) % across, i * across + (j + 1) % across
    triangles = np.stack([np.stack([a, b, c], -1), np.stack([a, c, d], -1)], 2).reshape(-1, 3)
    return vertices, triangles.astype(np.int64)


def _controls(graph, displacement=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0), **scales):
    rows = bone_skin.rest_controls(len(graph.arrays["control_kind"]))
    rows[:, :3], rows[:, 3:6] = displacement, rotation
    for name, value in scales.items():
        rows[:, bone_skin.CONTROL_FIELDS.index(name)] = value
    return rows
