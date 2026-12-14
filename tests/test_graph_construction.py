"""A graph SCP's authored work lives in the document (specification_052 §4.1): adding a graph file
splits it into the asset and the SCP's construction, the mesh is derived from both, and edits to
the construction rebuild the SCP as one undoable change."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from anthroforge.application import graph_assets, graph_constructions, graph_skin_cache
from anthroforge.application import graph_scp_file as codec
from anthroforge.core.graph_controls import KeyControl
from tests.conftest import wait_for_geometry
from tests.graph_fixtures import add_graph, graph_path

EDIT = (0.05, 0.0, 0.0, 0.0, 0.0, 0.0, 1.2, 1.0, 1.0)


def test_cold_joint_miss_does_not_block_an_unrelated_cached_binding():
    cache, started, release = graph_skin_cache.GraphSkinCache(), Event(), Event()
    binding = cache.get("binding", object)

    def slow_source():
        started.set()
        return release.wait(5)

    with ThreadPoolExecutor(max_workers=2) as pool:
        pool.submit(cache.get, "source", slow_source)
        try:
            assert started.wait(2)
            assert pool.submit(cache.get, "binding", object).result(2) is binding
        finally:
            release.set()


def faces(session, entity):
    item = session.document.entity(entity)
    return session.assets[item.result.asset].mesh.counts[1]


def vertices(session, entity):
    item = session.document.entity(entity)
    return np.array(session.assets[item.result.asset].mesh.array(0))


def settle(session, entity):
    wait_for_geometry(session, entity)
    session.wait()


def install(session, entity, value):
    from anthroforge.application import graph_operations

    result = graph_operations.install(session, entity, value)
    settle(session, entity)
    return result


def test_adding_a_graph_file_stores_its_construction_and_derives_the_same_mesh(session):
    entity = add_graph(session, "branched")
    document = codec.load(graph_path("branched"))
    assert session.document.entity(entity).construction == graph_constructions.construction(
        document
    )
    baked = graph_assets.baked(session.engine, document)
    assert np.allclose(vertices(session, entity), baked.array(0))


def test_a_construction_edit_rebuilds_the_scp_and_undoes_as_one_change(session):
    entity = add_graph(session, "capsule")
    before = faces(session, entity)
    session.command("graph.update", entity=entity, faces=400)
    settle(session, entity)
    assert session.document.entity(entity).construction.faces == 400
    assert faces(session, entity) < before
    session.command("undo")
    settle(session, entity)
    assert session.document.entity(entity).construction.faces != 400
    assert faces(session, entity) == before


def test_control_values_survive_an_edit_that_keeps_their_control(session):
    entity = add_graph(session, "branched")
    value = session.document.entity(entity).construction
    end = _end_key(session, entity)
    rest = vertices(session, entity)
    install(session, entity, replace(value, controls=((end, EDIT),)))
    moved = vertices(session, entity)
    assert not np.allclose(moved, rest)
    result = session.command("graph.update", entity=entity, faces=value.faces + 200)
    settle(session, entity)
    assert result == {"dropped": [], "rejoined": [], "hooks": []}
    assert session.document.entity(entity).construction.controls == ((end, EDIT),)


def test_values_of_controls_the_new_graph_lacks_are_dropped_and_reported(session):
    entity = add_graph(session, "branched")
    value = session.document.entity(entity).construction
    gone = _end_key(session, entity)  # Removing its branch removes this end control.
    rules = replace(value.rules, suppress=(*value.rules.suppress, gone.node))
    result = install(session, entity, replace(value, rules=rules, controls=((gone, EDIT),)))
    assert result == {"dropped": [gone.text()], "rejoined": [], "hooks": []}
    assert session.document.entity(entity).construction.controls == ()
    assert gone not in session.document.entity(entity).construction.keys


def test_a_construction_naming_a_missing_control_is_refused(session):
    entity = add_graph(session, "branched")
    value = session.document.entity(entity).construction
    with pytest.raises(ValueError, match="k999999 is not in the built graph"):
        replace(value, controls=((KeyControl(999999), EDIT),))


def test_a_control_scale_that_is_not_positive_is_refused_before_it_commits(session):
    """Codex review: the skinner rejects it only at evaluation, after the edit had applied."""
    entity = add_graph(session)
    key = session.document.entity(entity).construction.keys[0].text()
    reference = dict(target=entity, path=["construction", "controls", key, "scale"])
    before = session.document.entity(entity).construction
    with pytest.raises(ValueError, match="must be positive"):
        session.command("property.set", reference=reference, value=0.0)
    assert session.document.entity(entity).construction == before


def test_save_and_open_keep_the_construction(session, tmp_path):
    entity = add_graph(session, "branched")
    value = session.document.entity(entity).construction
    install(session, entity, replace(value, controls=((_end_key(session, entity), EDIT),)))
    expected = session.document.entity(entity).construction
    path = str(tmp_path / "graph.anthroforge")
    session.command("save", path=path, blocked_policy="wait")
    session.wait()
    session.command("open", path=path)
    session.wait()
    assert session.document.entity(entity).construction == expected


def test_the_editor_document_carries_the_construction_back(session):
    entity = add_graph(session, "branched")
    item = session.document.entity(entity)
    asset = session.assets[item.primitive.source]
    value = replace(item.construction, controls=((_end_key(session, entity), EDIT),))
    built = graph_skin_cache.built(session.engine, asset, value)
    rest = graph_skin_cache.rest(session.engine, asset, value)
    document = graph_constructions.editor_document(
        graph_skin_cache.source(asset), value, rest, built
    )
    assert graph_constructions.construction(document) == value


def test_delete_during_child_construction_finishes_surviving_geometry(session):
    """Ported from test_deletion: the parent goes while its child rebuilds."""
    root = session.command("scp.empty", name="Root")
    parent = session.command("scp.empty", name="Parent", parent=root)
    child = add_graph(session, "capsule", parent=parent)
    session.command("graph.update", entity=child, faces=400)
    session.command("scp.delete", entity=parent)
    session.wait(timeout=5)
    item = session.document.entity(child)
    assert item.parent == root and item.result.status == "ready"
    asset = session.assets[item.primitive.source]
    expected = graph_skin_cache.mesh(session.engine, asset, item.construction)
    assert faces(session, child) == expected.counts[1]
    assert not session.scheduler.errors


def _end_key(session, entity):
    item = session.document.entity(entity)
    asset = session.assets[item.primitive.source]
    arrays = graph_skin_cache.built(session.engine, asset, item.construction).arrays
    leaf = int(np.flatnonzero(arrays["key_degree"] == 1)[0])
    return KeyControl(int(arrays["key_nodes"][leaf]))


def test_authoring_surface_percentage_and_absolute_edit(session):
    entity = add_graph(session, "capsule")
    session.command("graph.update", entity=entity, keep_percent=15)
    settle(session, entity)
    value = session.document.entity(entity).construction
    assert value.keep_percent == 15 and value.faces == faces(session, entity)
    assert len(vertices(session, entity)) >= 300
    session.command("graph.update", entity=entity, faces=400)
    settle(session, entity)
    assert session.document.entity(entity).construction.keep_percent is None
