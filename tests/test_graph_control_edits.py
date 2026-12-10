"""Viewport edits of graph control values (specification_052 §4.2): `graph.controls.set` writes
rows by identity and rebuilds the SCP, a drag is one undo step, and gestures follow Shape mode."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import graph_control_edits as edits
from anthroforge.native.bone_skin import REST_CONTROL
from tests.graph_fixtures import add_graph
from tests.test_graph_construction import settle, vertices

MOVED = (0.0, 0.0, 0.08, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)


def test_setting_a_control_stores_it_sparsely_rebuilds_and_undoes(session):
    entity = add_graph(session, "branched")
    key = session.document.entity(entity).construction.keys[0]
    before = vertices(session, entity)
    session.command("graph.controls.set", entity=entity, controls={key.text(): MOVED})
    settle(session, entity)
    assert session.document.entity(entity).construction.controls == ((key, MOVED),)
    assert not np.allclose(vertices(session, entity), before)
    session.command("undo")
    settle(session, entity)
    assert session.document.entity(entity).construction.controls == ()
    assert np.allclose(vertices(session, entity), before)


def test_a_drag_of_several_updates_is_one_undo_step(session):
    entity = add_graph(session, "branched")
    key = session.document.entity(entity).construction.keys[0].text()
    session.begin()
    for height in (0.02, 0.05, 0.08):
        row = (0.0, 0.0, height, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
        session.command("graph.controls.set", entity=entity, controls={key: row})
    session.commit()
    settle(session, entity)
    assert session.document.entity(entity).construction.controls[0][1] == MOVED
    session.command("undo")
    assert session.document.entity(entity).construction.controls == ()


def test_a_row_back_at_rest_leaves_no_record(session):
    entity = add_graph(session, "branched")
    key = session.document.entity(entity).construction.keys[0].text()
    session.command("graph.controls.set", entity=entity, controls={key: MOVED})
    session.command("graph.controls.set", entity=entity, controls={key: REST_CONTROL})
    assert session.document.entity(entity).construction.controls == ()


@pytest.mark.parametrize(
    ("controls", "message"),
    [({"k999999": MOVED}, "k999999 is not in the built graph"), ({"FIRST": (1.0,)}, "nine")],
)
def test_unknown_controls_and_short_rows_are_refused(session, controls, message):
    entity = add_graph(session, "branched")
    first = session.document.entity(entity).construction.keys[0].text()
    controls = {first if k == "FIRST" else k: v for k, v in controls.items()}
    with pytest.raises(ValueError, match=message):
        session.command("graph.controls.set", entity=entity, controls=controls)


def test_a_bone_held_by_the_editor_refuses_viewport_edits(session):
    entity = add_graph(session, "branched")
    key = session.document.entity(entity).construction.keys[0].text()
    session.graph_holds.add(entity)
    with pytest.raises(ValueError):
        session.command("graph.controls.set", entity=entity, controls={key: MOVED})


def test_gestures_move_scale_and_turn_like_shape_mode(session):
    entity = add_graph(session, "branched")
    edit = edits.capture(session, entity)
    assert edit.values.shape == (len(edit.keys), 9) and edit.axes.shape == (len(edit.keys), 3, 3)
    moved = edits.gesture(edit, 2, edits.MOVE, (0.0, 0.01, 0.0))
    assert np.allclose(moved[2, :3], (0, 0.01, 0))
    assert np.array_equal(np.delete(moved, 2, 0), np.delete(edit.values, 2, 0))
    scaled = edits.gesture(edit, 2, edits.SCALE, (1.5, 1.0, 1.0))
    assert np.isclose(scaled[2, 6], 1.5)
    turned = edits.gesture(edit, 2, edits.ROTATE, (0.0, 0.0, 0.3))
    assert np.allclose(turned[2, 3:6], (0, 0, 0.3))


def test_an_fk_turn_carries_the_controls_downstream_and_not_the_root(session):
    entity = add_graph(session, "branched")
    edit = replace(edits.capture(session, entity), rotation="fk")
    handles = np.flatnonzero(edit.built.arrays["control_kind"] == 2)
    turns = [edits.gesture(edit, int(k), edits.ROTATE, (0.0, 0.0, 0.3)) for k in handles]
    changed = [np.flatnonzero(np.any(t != edit.values, axis=1)) for t in turns]
    assert max(len(c) for c in changed) > 1
    assert all(edit.root not in c for c in changed)
