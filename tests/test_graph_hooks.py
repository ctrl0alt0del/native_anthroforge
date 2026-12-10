"""Hooks on graph SCP controls (specification_052 §6, Q28): the hook's motion joins the control
values at evaluation, so the mesh and jointed children follow, and nothing authored changes."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import graph_editing
from anthroforge.application import graph_scp_file as codec
from tests.graph_fixtures import add_graph, bend
from tests.test_graph_construction import _end_key
from tests.test_graph_joints import (  # noqa: F401  (pair is a fixture)
    matrix,
    pair,
    set_all,
    suppressed,
)

SHIFT = (0.0, -0.06, 0.09)


def elements(session, entity, keys=None):
    keys = keys or session.document.entity(entity).construction.keys
    return [dict(kind="GRAPH", target=entity, part=key.text()) for key in keys]


def hooked(session, entity, keys=None):
    hook = session.command("hook.create", elements=elements(session, entity, keys))
    session.wait()
    return hook


def move(session, hook, shift=(0.0, 0.0, 0.0), scale=1.0):
    centre = np.reshape(session.document.control(hook).matrix, (4, 4))[:3, 3]
    values = [*(centre + shift).tolist(), 0, 0, 0, scale, scale, scale]
    session.command("control.transform", control=hook, values=values)
    session.wait()


def vertices(session, entity):
    return session.assets[session.document.entity(entity).result.asset].mesh.array(0).copy()


def test_a_hooked_control_moves_like_the_same_authored_edit(session):
    entity = add_graph(session)
    first = session.document.entity(entity).construction.keys[0]
    authored = session.document.entity(entity).construction
    hook = hooked(session, entity, [first])
    move(session, hook, (0.0, 0.0, 0.08))
    moved = vertices(session, entity)
    assert session.document.entity(entity).construction == authored
    session.command("hook.update", control=hook, enabled=False)
    session.wait()
    bend(session, entity, 0.08)
    session.wait()
    np.testing.assert_allclose(moved, vertices(session, entity), atol=1e-9)


def test_disabling_the_hook_restores_the_authored_surface(session):
    entity = add_graph(session)
    before = vertices(session, entity)
    hook = hooked(session, entity)
    move(session, hook, SHIFT)
    assert not np.allclose(vertices(session, entity), before)
    session.command("hook.update", control=hook, enabled=False)
    session.wait()
    np.testing.assert_allclose(vertices(session, entity), before, atol=1e-12)


def test_hook_scale_multiplies_the_cross_section_scale(session):
    entity = add_graph(session)
    first = session.document.entity(entity).construction.keys[0]
    hook = hooked(session, entity, [first])
    move(session, hook, scale=1.5)
    scaled = vertices(session, entity)
    session.command("hook.update", control=hook, enabled=False)
    row = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.5, 1.0, 1.0)
    session.command("graph.controls.set", entity=entity, controls={first.text(): row})
    session.wait()
    np.testing.assert_allclose(scaled, vertices(session, entity), atol=1e-9)


def test_hooking_every_parent_control_carries_the_jointed_child(session, pair):  # noqa: F811
    parent, child = pair
    before = matrix(session, child)
    move(session, hooked(session, parent), SHIFT)
    after = matrix(session, child)
    assert np.allclose(after[:3, :3], before[:3, :3], atol=1e-9)
    assert np.allclose(after[:3, 3] - before[:3, 3], SHIFT, atol=1e-9)
    assert session.document.entity(child).status == "ready"


def test_only_controls_of_a_graph_scp_can_be_hooked(session):
    entity = add_graph(session)
    with pytest.raises(ValueError, match="graph control identity"):
        session.command("hook.create", elements=[dict(kind="GRAPH", target=entity, part="x1")])
    with pytest.raises(ValueError, match="Only a control of a graph SCP"):
        session.command("hook.create", elements=[dict(kind="GRAPH", target=entity, part="k99999")])
    group = session.command("scp.empty", name="Group", parent=entity)
    with pytest.raises(ValueError, match="Only a control of a graph SCP"):
        session.command("hook.create", elements=[dict(kind="GRAPH", target=group, part="k0")])


def test_save_and_open_keep_the_graph_binding_and_its_effect(session, tmp_path):
    entity = add_graph(session)
    hook = hooked(session, entity)
    move(session, hook, SHIFT)
    moved = vertices(session, entity)
    path = str(tmp_path / "hooked.anthroforge")
    session.command("save", path=path, blocked_policy="wait")
    session.command("open", path=path)
    session.wait()
    assert session.document.control(hook).bindings[0].element.kind == "GRAPH"
    np.testing.assert_allclose(vertices(session, entity), moved, atol=1e-12)


def bound_parts(session, hook):
    return [b.element.part for b in session.document.control(hook).bindings]


def test_a_graph_edit_drops_the_bindings_of_removed_controls_with_a_report(session):
    entity = add_graph(session, "branched")
    before = session.document.entity(entity).construction.keys
    hook = hooked(session, entity)
    result = suppressed(session, entity, _end_key(session, entity))
    after = session.document.entity(entity).construction.keys
    gone = [key.text() for key in before if key not in after]
    name = session.document.control(hook).name
    assert gone and result["hooks"] == [
        f"{name} no longer moves control {part}: the edit removed it." for part in gone
    ]
    assert bound_parts(session, hook) == [key.text() for key in before if key in after]


def test_a_prepare_rebuild_moves_bindings_to_the_nearest_controls_and_undoes_once(session):
    entity = add_graph(session)
    hook = hooked(session, entity)
    before = bound_parts(session, hook)
    document = graph_editing.open_state(session, entity)[1].document
    changed = replace(document.preparation, target=document.preparation.target + 1)
    data = codec.encode(replace(document, preparation=changed))
    session.command("graph.apply", entity=entity, data=data)
    session.wait()
    keys = {k.text() for k in session.document.entity(entity).construction.keys}
    assert bound_parts(session, hook) and set(bound_parts(session, hook)) <= keys
    session.command("undo")
    assert bound_parts(session, hook) == before


def follower(session, leader, moved_entity):
    """A hook moving every control of `moved_entity` that follows `leader`'s first control."""
    hook = hooked(session, moved_entity)
    part = session.document.entity(leader).construction.keys[0].text()
    session.command("hook.follow", control=hook, entity=leader, part=part)
    session.wait()
    return hook, part


def world(session, hook):
    return np.reshape(session.document.control(hook).result.matrix, (4, 4))


def test_a_hook_following_a_graph_control_carries_what_it_moves(session, tmp_path):
    leader = add_graph(session, label="Leader")
    moved_entity = add_graph(session, parent=leader, label="Moved")
    hook, part = follower(session, leader, moved_entity)
    before, frame = vertices(session, moved_entity), world(session, hook)
    set_all(session, leader, (*SHIFT, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0))
    np.testing.assert_allclose(world(session, hook)[:3, 3] - frame[:3, 3], SHIFT, atol=1e-9)
    np.testing.assert_allclose(
        vertices(session, moved_entity) - before, [SHIFT] * len(before), atol=1e-9
    )
    path = str(tmp_path / "follow.anthroforge")
    session.command("save", path=path, blocked_policy="wait")
    session.command("open", path=path)
    session.wait()
    assert session.document.control(hook).follow_part == part


def test_following_a_control_the_hook_moves_is_refused(session, pair):  # noqa: F811
    """Its own bone, or through a joint: the parent's motion carries the jointed child."""
    parent, child = pair
    hook = hooked(session, parent)
    part = session.document.entity(child).construction.keys[0].text()
    with pytest.raises(ValueError, match="cannot follow a control it moves"):
        session.command("hook.follow", control=hook, entity=child, part=part)


def test_following_a_control_of_its_own_bone_is_refused(session):
    entity = add_graph(session)
    hook = hooked(session, entity)
    part = session.document.entity(entity).construction.keys[0].text()
    with pytest.raises(ValueError, match="cannot follow a control it moves"):
        session.command("hook.follow", control=hook, entity=entity, part=part)
    assert session.document.control(hook).follow == ""


def test_linking_a_control_of_the_followed_bone_is_refused(session):
    """Codex review: a link closes the same cycle as a follow, so it is refused the same way."""
    leader = add_graph(session)
    entity = add_graph(session, parent=leader)
    hook = hooked(session, entity)
    keys = session.document.entity(leader).construction.keys
    session.command("hook.follow", control=hook, entity=leader, part=keys[0].text())
    element = dict(kind="GRAPH", target=leader, part=keys[0].text())
    with pytest.raises(ValueError, match="cannot move an object it follows"):
        session.command("hook.link", control=hook, elements=[element])
    assert all(b.element.target == entity for b in session.document.control(hook).bindings)


def test_following_the_jointed_bone_it_moves_finishes_as_a_failed_cycle(session):
    """The joint reads the child's own control frame, which the hook moves: `control.follow`
    accepts the cycle, like any other, and it finishes as failed instead of never finishing."""
    child = add_graph(session, parent=add_graph(session))
    hook = hooked(session, child)
    session.command("control.follow", control=hook, entity=child)
    session.wait(timeout=5)
    assert session.document.entity(child).result.status == "failed"
    assert not session.scheduler.blocked
    with pytest.raises(ValueError, match="cannot follow a control it moves"):
        session.command("hook.follow", control=hook, entity=child)


def test_a_hook_whose_followed_control_is_removed_stays_where_it_was(session):
    leader = add_graph(session, "branched")
    moved_entity = add_graph(session, parent=leader)
    hook = hooked(session, moved_entity)
    gone = _end_key(session, leader)
    session.command("hook.follow", control=hook, entity=leader, part=gone.text())
    session.wait()
    frame = world(session, hook)
    result = suppressed(session, leader, gone)
    name = session.document.control(hook).name
    assert (
        f"{name} no longer follows control {gone.text()}: the edit removed it." in result["hooks"]
    )
    item = session.document.control(hook)
    assert item.follow == "" and item.follow_part == ""
    np.testing.assert_allclose(np.reshape(item.matrix, (4, 4)), frame, atol=1e-12)
