"""Edit in graph editor (specification_052 §4, Q5, Q18): a document bone opens in the editor,
other edits of it are refused while the editor holds it, and Apply brings the result back as one
undoable change."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import (
    graph_editing,
    graph_editor_graph,
    graph_editor_shape,
    graph_proposals,
)
from anthroforge.application import graph_scp_file as codec
from tests.conftest import wait_for_geometry
from tests.graph_fixtures import add_graph


def settle(session, entity):
    wait_for_geometry(session, entity)
    session.wait()


def vertices(session, entity):
    item = session.document.entity(entity)
    return np.array(session.assets[item.result.asset].mesh.array(0))


def test_opening_shows_the_document_bone_and_holds_it(session):
    entity = add_graph(session, "branched")
    _, state = graph_editing.open_state(session, entity)
    assert state.shaped is not None and state.document.graph is not None
    assert entity in session.graph_holds
    with pytest.raises(ValueError, match="open in the graph editor"):
        session.command("graph.update", entity=entity, faces=600)
    session.command("graph.release", entity=entity)
    session.command("graph.update", entity=entity, faces=600)
    assert session.document.entity(entity).construction.faces == 600


def test_applying_a_shape_edit_changes_only_the_construction_and_undoes_once(session):
    entity = add_graph(session, "branched")
    source = session.document.entity(entity).primitive.source
    before = vertices(session, entity)
    editor, state = graph_editing.open_state(session, entity)
    state = graph_editor_shape.set_controls(state, graph_editor_shape.scaled(state, 0, (1.3, 1, 1)))
    session.command("graph.apply", entity=entity, data=codec.encode(state.document))
    settle(session, entity)
    item = session.document.entity(entity)
    assert item.primitive.source == source and len(item.construction.controls) == 1
    assert not np.allclose(vertices(session, entity), before)
    session.command("undo")
    settle(session, entity)
    assert session.document.entity(entity).construction.controls == ()
    assert np.allclose(vertices(session, entity), before)


def test_applying_a_graph_edit_keeps_the_asset(session):
    entity = add_graph(session, "branched")
    source = session.document.entity(entity).primitive.source
    editor, state = graph_editing.open_state(session, entity)
    threshold = state.document.graph.threshold * 0.5
    state = graph_editor_graph.set_threshold(editor, state, threshold)
    session.command("graph.apply", entity=entity, data=codec.encode(state.document))
    settle(session, entity)
    item = session.document.entity(entity)
    assert item.construction.threshold == threshold and item.primitive.source == source


def test_a_prepare_stage_change_gives_the_bone_a_new_asset(session):
    entity = add_graph(session, "capsule")
    source = session.document.entity(entity).primitive.source
    _, state = graph_editing.open_state(session, entity)
    document = state.document
    changed = replace(document.preparation, target=document.preparation.target + 1)
    session.command(
        "graph.apply", entity=entity, data=codec.encode(replace(document, preparation=changed))
    )
    settle(session, entity)
    assert session.document.entity(entity).primitive.source != source
    session.command("undo")
    assert session.document.entity(entity).primitive.source == source


def test_equal_prepared_data_is_no_prepare_change(session):
    entity = add_graph(session, "capsule")
    document = graph_editing.open_state(session, entity)[1].document
    raw = document.graph.raw
    copied = replace(raw, nodes=np.array(raw.nodes))  # Equal values in a new array.
    assert graph_proposals.same_preparation(
        document, replace(document, graph=replace(document.graph, raw=copied))
    )


def test_apply_needs_the_bone_open(session):
    entity = add_graph(session, "capsule")
    _, state = graph_editing.open_state(session, entity)
    graph_editing.release(session, entity)
    with pytest.raises(ValueError, match="Open the bone"):
        session.command("graph.apply", entity=entity, data=codec.encode(state.document))
