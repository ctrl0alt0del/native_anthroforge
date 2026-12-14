"""Graph-to-graph joints (specification_052 §5): a graph child joins its graph parent at the
closest control pair, stays seated exactly through parent, child and pose edits, and the CPU and
CUDA kernels place it identically."""

from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from anthroforge.application import (
    dependencies,
    graph_editing,
    graph_frames,
    graph_joints,
    graph_operations,
    graph_skin_cache,
    joint_operations,
)
from anthroforge.application import graph_scp_file as codec
from anthroforge.core.graph_controls import KeyControl
from anthroforge.core.joints import Joint
from anthroforge.core.results import Port
from anthroforge.native import attachment_executor, scp_attachment_adapter
from tests.graph_fixtures import add_graph
from tests.test_graph_construction import _end_key, settle

REST = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)


@pytest.fixture
def pair(session):
    parent = add_graph(session, "capsule", label="Parent")
    child = add_graph(session, "capsule", parent=parent, label="Child")
    session.command("scp.transform", entity=child, values=[0.2, 0.15, 1.3, 25, 10, 0, 1, 1, 1])
    session.command("scp.recapture", entity=child)
    session.wait()
    return parent, child


@pytest.fixture
def branched_pair(session):
    parent = add_graph(session, "branched", label="Parent")
    child = add_graph(session, "capsule", parent=parent, label="Child")
    session.command("scp.transform", entity=child, values=[0.2, 0.15, 1.3, 25, 10, 0, 1, 1, 1])
    session.command("scp.recapture", entity=child)
    session.wait()
    return parent, child


def matrix(session, entity):
    return np.reshape(session.document.entity(entity).matrix, (4, 4))


def joint_points(session, child):
    """The joint point carried through the parent's frame and through the child's own frame."""
    item = session.document.entity(child)
    parent = session.document.entity(item.parent)
    sides = [joint_operations.frames(session.engine, e, session.assets) for e in (parent, item)]
    pair = sides[0].index(item.joint.parent), sides[1].index(item.joint.child)
    binding = np.asarray(item.attachment.binding)
    tips = graph_joints.transformed(joint_operations.world(parent), sides[0].points())
    origin, axis = tips[4 * pair[0]], tips[4 * pair[0] + 1 : 4 * pair[0] + 4] - tips[4 * pair[0]]
    through_parent = origin + axis.T @ binding[15:18]
    own = sides[1].origins[pair[1]] + sides[1].axes[pair[1]] @ binding[18:21]
    return through_parent, graph_joints.transformed(joint_operations.world(item), own[None])[0]


def own_frames(session, entity):
    return joint_operations.frames(session.engine, session.document.entity(entity), session.assets)


def set_all(session, entity, row):
    keys = session.document.entity(entity).construction.keys
    session.command("graph.controls.set", entity=entity, controls={k.text(): row for k in keys})
    settle(session, entity)
    session.wait()


def test_capture_chooses_the_closest_pair_and_keeps_the_child_in_place(session, pair):
    parent, child = pair
    item = session.document.entity(child)
    assert item.status == "ready" and item.joint is not None and not item.joint.manual
    assert item.attachment.binding[0] == int(item.attachment.binding[0])
    a, b = joint_points(session, child)
    assert np.allclose(a, b, atol=1e-9)
    sides = [own_frames(session, e) for e in (parent, child)]
    worlds = [joint_operations.world(session.document.entity(e)) for e in (parent, child)]
    chosen = graph_joints.automatic(*worlds, *sides)
    assert (sides[0].keys[chosen[0]], sides[1].keys[chosen[1]]) == (
        item.joint.parent,
        item.joint.child,
    )


def test_cancelled_joint_update_skips_remaining_bones(session, pair, monkeypatch):
    cancel, visited = Event(), []
    child = session.document.entity(pair[1])
    sibling = replace(child, id="sibling")

    def stop(engine, item, parent, assets, cache):
        visited.append(item.id)
        cancel.set()
        return (), ()

    monkeypatch.setattr(joint_operations, "dispatched", stop)
    entities = [session.document.entity(pair[0]), child, sibling]
    active = {child.id, sibling.id}
    joint_operations.inputs(session.engine, entities, session.assets, active, cancel)
    assert visited == [child.id]


def test_a_rigid_parent_move_carries_the_child(session, pair):
    parent, child = pair
    before, child_before = matrix(session, parent), matrix(session, child)
    session.command("scp.transform", entity=parent, values=[0.5, -0.3, 0.2, 0, 30, 15, 1, 1, 1])
    session.wait()
    expected = matrix(session, parent) @ np.linalg.inv(before) @ child_before
    assert np.allclose(matrix(session, child), expected, atol=1e-9)


def test_moving_every_parent_control_translates_the_child(session, pair):
    parent, child = pair
    before = matrix(session, child)
    set_all(session, parent, (0.0, -0.06, 0.09, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0))
    after = matrix(session, child)
    assert np.allclose(after[:3, :3], before[:3, :3], atol=1e-9)
    assert np.allclose(after[:3, 3] - before[:3, 3], (0.0, -0.06, 0.09), atol=1e-9)


def test_a_reshaped_child_stays_seated(session, pair):
    _, child = pair
    before = matrix(session, child)
    set_all(session, child, (0.0, -0.06, 0.09, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0))
    after = matrix(session, child)
    moved = before[:3, :3] @ np.array((0.0, -0.06, 0.09))
    assert np.allclose(after[:3, 3] - before[:3, 3], -moved, atol=1e-9)
    assert np.allclose(*joint_points(session, child), atol=1e-9)


def test_a_thicker_parent_pushes_the_child_out_and_keeps_it_seated(session, pair):
    parent, child = pair
    before = matrix(session, child)
    set_all(session, parent, (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.3, 1.0, 1.0))
    assert not np.allclose(matrix(session, child), before, atol=1e-6)
    assert np.allclose(*joint_points(session, child), atol=1e-9)


def test_a_handle_lift_inside_the_branch_does_not_swing_the_joint_frame(session):
    entity = add_graph(session, "capsule")
    keys = session.document.entity(entity).construction.keys
    end = next(i for i, k in enumerate(keys) if k.text()[0] == "k")
    mid = next(k for k in keys if k.text()[0] == "m")
    rest = own_frames(session, entity)
    lift = (0.0, 0.0, 0.05, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
    session.command("graph.controls.set", entity=entity, controls={mid.text(): lift})
    settle(session, entity)
    lifted = own_frames(session, entity)
    turn = graph_joints.unit_columns(lifted.axes[end]) @ graph_joints.unit_columns(rest.axes[end]).T
    assert np.degrees(np.arccos(np.clip((np.trace(turn) - 1) / 2, -1, 1))) < 0.5


def built_graph(session, entity):
    item = session.document.entity(entity)
    asset = session.assets[item.primitive.source]
    return graph_skin_cache.built(session.engine, asset, item.construction)


def frames_at(built, rows):
    return graph_joints.joint_frames(built, graph_frames.control_frames(built, rows), rows)


def turn(degrees, axis):
    vector = np.zeros(3)
    vector[axis] = np.radians(degrees)
    return graph_joints.rotations(vector[None])[0]


@pytest.mark.parametrize("degrees, axis", [(10, 0), (10, 1), (10, 2), (25, 0)])
def test_a_rigid_turn_of_a_branched_graph_turns_every_end_frame_by_it(session, degrees, axis):
    """The lever swing alone loses the roll about the lever; the off-branch twist restores it."""
    built = built_graph(session, add_graph(session, "branched"))
    points = np.asarray(built.arrays["control_points"], float)
    rest_rows = np.tile(REST, (len(points), 1))
    rotation, centre = turn(degrees, axis), points.mean(axis=0)
    rows = rest_rows.copy()
    rows[:, :3] = (points - centre) @ rotation.T + centre - points
    rest, turned = frames_at(built, rest_rows), frames_at(built, rows)
    ends = [i for i, key in enumerate(rest.keys) if key.text()[0] == "k"]
    for end in ends:
        expected = rotation @ graph_joints.unit_columns(rest.axes[end])
        assert np.allclose(graph_joints.unit_columns(turned.axes[end]), expected, atol=1e-9)


def test_the_twist_is_zero_at_rest_and_absent_on_a_single_branch(session):
    built = built_graph(session, add_graph(session, "capsule"))
    near = graph_frames.control_samples(built.arrays)
    assert graph_joints.home_branches(built.arrays, near).all()
    rest_rows = np.tile(REST, (len(near), 1))
    frames = graph_frames.control_frames(built, rest_rows)
    swings = graph_joints.rotations(np.random.default_rng(1).normal(size=(len(near), 3)))
    far = np.zeros(len(near), np.int64)
    same = graph_joints.twisted(built.arrays, frames, near, far, np.arange(len(near)), swings)
    assert np.array_equal(same, swings)


def test_cpu_and_cuda_place_the_child_identically(session, pair):
    _, child = pair
    entities = list(session.document.entities)
    joints = joint_operations.inputs(session.engine, entities, session.assets, {child})
    assert not joints[1]
    gathered, errors = scp_attachment_adapter.gather(entities, {child}, {}, joints)
    assert not errors
    cpu, _ = attachment_executor.execute(gathered, Event(), "cpu")
    cuda, _ = attachment_executor.execute(gathered, Event(), "cuda")
    assert np.allclose(cpu, cuda, atol=1e-12, rtol=0)


def test_turning_the_parent_joint_control_turns_the_child(session, pair):
    parent, child = pair
    key = session.document.entity(child).joint.parent
    before = matrix(session, child)
    turn = (0.0, 0.0, 0.0, 0.0, 0.0, 0.3, 1.0, 1.0, 1.0)
    session.command("graph.controls.set", entity=parent, controls={key.text(): turn})
    settle(session, parent)
    session.wait()
    after = matrix(session, child)
    rotated = graph_joints.rotations(np.array([[0.0, 0.0, 0.3]]))[0]
    assert np.allclose(after[:3, :3], rotated @ before[:3, :3], atol=1e-9)
    assert np.allclose(*joint_points(session, child), atol=1e-9)


def test_a_picked_pair_is_kept_until_a_control_disappears(session, pair):
    parent, child = pair
    item, owner = session.document.entity(child), session.document.entity(parent)
    sides = [joint_operations.frames(session.engine, e, session.assets) for e in (owner, item)]
    worlds = [joint_operations.world(e) for e in (owner, item)]
    picked = Joint(sides[0].keys[-1], sides[1].keys[-1], manual=True)
    assert joint_operations.chosen(picked, *worlds, *sides)[0] == picked
    gone = replace(picked, parent=KeyControl(999999))
    joint, _ = joint_operations.chosen(gone, *worlds, *sides)
    assert not joint.manual and joint == replace(item.joint, manual=False)


def test_save_and_open_keep_the_joint(session, pair, tmp_path):
    _, child = pair
    expected = session.document.entity(child)
    path = str(tmp_path / "joint.anthroforge")
    session.command("save", path=path, blocked_policy="wait")
    session.wait()
    session.command("open", path=path)
    session.wait()
    reopened = session.document.entity(child)
    assert reopened.joint == expected.joint
    assert reopened.attachment.binding == expected.attachment.binding


def test_a_reflected_parent_places_a_proper_child_seated(session, pair):
    parent, child = pair
    reflection = tuple(np.diag((-1.0, 1.0, 1.0, 1.0)).reshape(16).tolist())
    item, owner = session.document.entity(child), session.document.entity(parent)
    item = replace(item, attachment=replace(item.attachment, parent_instance="mirror"))
    captured = joint_operations.capture(session.engine, item, owner, session.assets, reflection)
    gathered = reflected_plan(session, captured, reflection)
    slots = attachment_executor.attachment_plans.acquire(gathered).slots
    for backend in ("cpu", "cuda"):
        placed, status = attachment_executor.execute(gathered, Event(), backend)
        result = np.reshape(placed[slots[child]], (4, 4))
        assert status[slots[child]] == 0 and np.linalg.det(result[:3, :3]) > 0
        assert np.allclose(result, np.reshape(item.matrix, (4, 4)), atol=1e-9)


def reflected_plan(session, captured, reflection):
    entities = [captured if e.id == captured.id else e for e in session.document.entities]
    joints = joint_operations.inputs(session.engine, entities, session.assets, {captured.id})
    rows = {captured.id: reflection}
    return scp_attachment_adapter.gather(entities, {captured.id}, rows, joints)[0]


def pick_another_parent_node(session, parent, child):
    automatic = session.document.entity(child).joint
    owner = session.document.entity(parent).construction.keys
    other = next(k for k in owner if k != automatic.parent)
    session.command("joint.pick", entity=child, parent=other.text())
    session.wait()
    return automatic, other


def test_pick_recaptures_with_the_picked_controls_and_reset_returns_to_automatic(session, pair):
    parent, child = pair
    automatic, other = pick_another_parent_node(session, parent, child)
    item = session.document.entity(child)
    assert item.joint == Joint(other, automatic.child, manual=True) and item.status == "ready"
    assert np.allclose(*joint_points(session, child), atol=1e-9)
    session.command("undo")
    assert session.document.entity(child).joint == automatic
    session.command("redo")
    session.command("joint.reset", entity=child)
    session.wait()
    assert session.document.entity(child).joint == automatic


def test_pick_refuses_unknown_controls_and_non_graph_parents(session, pair):
    parent, child = pair
    with pytest.raises(ValueError, match="k999999 is not in Parent's graph"):
        session.command("joint.pick", entity=child, parent="k999999")
    with pytest.raises(ValueError, match="has no graph joint"):
        session.command("joint.pick", entity=parent, child="k4")


def test_a_captured_joint_reads_its_parents_geometry(session, pair):
    """The joint arrives by capture after import, and is the only edge to the parent's geometry
    since 0.5.2: the cached dependency graph must notice it."""
    parent, child = pair
    assert session.document.entity(child).joint is not None
    edges = dependencies.graph(session.document)[Port(child, "pose")]
    assert Port(parent, "geometry") in edges


def test_follow_rotation_is_the_only_attachment_setting(session, pair):
    """Surface anchors and their locks left in 0.5.2 (stage D part 3)."""
    parent, child = pair
    with pytest.raises(ValueError, match="root has no parent"):
        session.command("scp.attachment", entity=parent, follow_rotation=False)
    session.command("scp.attachment", entity=child, follow_rotation=False)
    assert session.document.entity(child).attachment.follow_rotation is False


def test_origin_move_puts_the_origin_on_the_joint_and_keeps_the_child_seated(session, pair):
    parent, child = pair
    item = session.document.entity(child)
    before = session.engine.world_point(item.matrix, item.geometry_offset)
    joint = joint_points(session, child)[1]
    session.command("scp.origin", entity=child)
    session.wait()
    item = session.document.entity(child)
    assert session.engine.world_point(item.matrix, item.geometry_offset) == pytest.approx(before)
    assert matrix(session, child)[:3, 3] == pytest.approx(joint, abs=1e-9)
    session.command("scp.transform", entity=parent, values=[0.5, -0.3, 0.2, 0, 30, 15, 1, 1, 1])
    session.wait()
    assert np.allclose(*joint_points(session, child), atol=1e-9)


def test_a_structure_edit_keeping_the_joint_nodes_reprojects_without_a_report(
    session, branched_pair
):
    parent, child = branched_pair
    joint = session.document.entity(child).joint
    faces = session.document.entity(parent).construction.faces
    result = session.command("graph.update", entity=parent, faces=faces + 200)
    settle(session, parent)
    session.wait()
    assert result["rejoined"] == [] and session.document.entity(child).joint == joint
    assert np.allclose(*joint_points(session, child), atol=1e-9)


def suppressed(session, entity, key):
    """Suppress the branch of an end control, which removes that control."""
    value = session.document.entity(entity).construction
    rules = replace(value.rules, suppress=(*value.rules.suppress, key.node))
    result = graph_operations.install(session, entity, replace(value, rules=rules))
    settle(session, entity)
    session.wait()
    return result


def test_a_vanished_joint_node_rejoins_at_the_closest_nodes_with_a_report(session, branched_pair):
    parent, child = branched_pair
    gone = _end_key(session, parent)  # Suppressing its branch removes this end control.
    session.command("joint.pick", entity=child, parent=gone.text())
    session.wait()
    before = matrix(session, child)
    result = suppressed(session, parent, gone)
    lost = f"node {gone.text()} is no longer in Parent's graph. Its picked nodes are cleared."
    assert result["rejoined"] == [f"Child rejoins at the closest nodes: {lost}"]
    item = session.document.entity(child)
    assert item.status == "ready" and not item.joint.manual
    assert np.allclose(matrix(session, child), before)
    assert np.allclose(*joint_points(session, child), atol=1e-9)


def test_a_prepare_rebuild_rejoins_the_bone_where_it_stands_and_undoes_once(session, pair):
    _, child = pair
    joint, before = session.document.entity(child).joint, matrix(session, child)
    document = graph_editing.open_state(session, child)[1].document
    changed = replace(document.preparation, target=document.preparation.target + 1)
    data = codec.encode(replace(document, preparation=changed))
    result = session.command("graph.apply", entity=child, data=data)
    settle(session, child)
    session.wait()
    assert result["rejoined"] == ["Child rejoins at the closest nodes after its rebuild."]
    item = session.document.entity(child)
    assert item.status == "ready" and np.allclose(matrix(session, child), before)
    assert np.allclose(*joint_points(session, child), atol=1e-9)
    session.command("undo")
    assert session.document.entity(child).joint == joint
