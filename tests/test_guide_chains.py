"""Generic region inference, explicit overrides and numerical capture."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from anthroforge.application import guide_chain_capture as capture
from anthroforge.application import guide_chain_geometry as geometry
from anthroforge.application import storage
from anthroforge.application.guide_chain_detection import Region, ordered
from anthroforge.avbd_runtime import batch_support, chain_bridges
from anthroforge.avbd_runtime.build_tree import GuideBuildTree
from anthroforge.core import guide_batch_copy, guide_batches
from anthroforge.core.entities import SCP
from anthroforge.core.guide_chains import Chain
from tests.graph_fixtures import add_graph
from tests.test_guide_batches import selected
from tests.test_scp_skin_policy import capture_recipe
from tests.test_skin_jobs import mock_builder


@pytest.fixture(autouse=True)
def bounded(monkeypatch):
    mock_builder(monkeypatch)


def branching(session):
    entities = tuple(SCP(k, id=k, parent=p) for k, p in [
        ("root", ""), ("a", "root"), ("b", "root"), ("c", "root"),
        ("i", "a"), ("j", "b"), ("k", "b"), ("m", "c"),
        ("small", "i"), ("tip", "i"), ("end", "tip"),
    ])
    doc = replace(session.document, entities=entities)
    bones = {e.id: SimpleNamespace(length=1, slender=False) for e in entities}
    for key in ("i", "j", "k", "m"):
        bones[key] = SimpleNamespace(length=4, slender=True)
    bones["small"] = SimpleNamespace(length=.15, slender=False)
    return Region(SimpleNamespace(document=doc)), bones


def test_unshared_paths_trim_compact_supports_and_skip_small_spurs(session):
    region, bones = branching(session)
    paths = region.candidates(bones)
    assert paths == [["i", "tip", "end"], ["j"], ["k"], ["m"]]
    assert "small" in bones


def test_spatial_order_after_rotation_with_unrelated_names():
    paths = [["b"], ["a"], ["z"]]
    points = {"b": 4., "a": -3., "z": .1}
    segments = {k: ([0., i, 0.], [0., i, 3.]) for k, i in points.items()}
    assert ordered(paths, segments) == [["a"], ["z"], ["b"]]


def test_single_path_preview_still_has_two_perpendicular_axes():
    segments = {"a": ([0., 0., 0.], [0., 0., 1.])}
    basis = geometry.projection(segments, [["a"]])
    np.testing.assert_allclose(basis @ basis.T, np.eye(2))


def test_distinct_mirror_paths_and_unmatched_rules():
    rows = (Chain(("a",), .5, True), Chain(("b",), .5))
    groups = {"a": {"", "plane"}, "b": {"", "plane"}}
    assert capture.connected_pairs(rows, groups) == [(rows, ""), (rows, "plane")]
    groups["a"].remove("plane")
    with pytest.raises(ValueError, match="matching mirror"):
        capture.connected_pairs(rows, groups)


def test_disabled_gap_never_skips_to_next_path():
    rows = tuple(Chain((key,), .5, key in "ac") for key in "abcd")
    pairs = capture.connected_pairs(rows, {k: {""} for k in "abcd"})
    assert pairs == [(rows[:2], ""), (rows[2:], "")]


def test_bent_path_uses_arc_length_and_tracks_first_joint():
    segments = {"1": ([0, 0, 0], [1, 0, 0]), "2": ([1, 0, 0], [1, 3, 0])}
    points = geometry.axis(segments, ["1", "2"])
    assert points[1, 3] == .25
    assert geometry.plane(points, None)[0] == 0
    index, point, normal = geometry.plane(points, .5)
    assert index == 1
    np.testing.assert_allclose(point, [1, 1, 0])
    np.testing.assert_allclose(normal, [0, 1, 0])


def test_intersects_edges_at_fractional_depth_and_keeps_both_supports():
    points = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
    faces = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 3, 2]])
    cut = chain_bridges.clipped(points, faces, [0, 0, .2], [0, 0, 1])
    assert len(cut) == 6 and cut[:, 2].max() == pytest.approx(.2)
    masks = batch_support.sample_masks({1: frozenset([3, 65])}, 2, np.array([1]), cut[:1])
    assert masks.tolist() == [[8, 2]]


@pytest.mark.parametrize("depth", [None, False, 0, 1.01, float("inf"), float("nan")])
def test_single_bone_requires_valid_percentage(depth):
    with pytest.raises(ValueError):
        Chain(("a",), depth)


def test_copy_and_release_do_not_bridge_across_a_missing_chain():
    members = tuple("abcd")
    paths = tuple(Chain((key,), .6, key != "d") for key in members)
    group = guide_batches.Batch("g", "Fan", members, chains=paths)
    ids = {k: "new" + k for k in members}
    copy = guide_batch_copy.copy_batch(group, ids, set())
    assert copy.chains[1].members == ("newb",)
    kept = guide_batches.without(copy, {"newb"})
    assert [c.connect for c in kept.chains] == [False, True, False]
    assert not guide_batches.without(kept, {"newd"}).chains


@pytest.fixture
def fan(session, assembly):
    root, first = assembly
    second = add_graph(session, "capsule", parent=root, label="Other")
    session.command("scp.transform", entity=second, values=[7, 3, 0, 0, 0, 0, 1, 1, 1])
    session.wait()
    data = session.command("guide.chains.detect", member=first)
    assert data["root"] == root
    assert {c["members"][0] for c in data["detected"]} == {first, second}
    return dict(member=first, root=root, label="Pair", revision=data["revision"],
                chains=data["detected"])


def test_command_is_atomic_persistent_and_compiled(session, fan, tmp_path):
    before = session.document.guiding_surface
    fan["chains"][0]["depth"] = .67
    session.command("guide.chains.configure", **fan)
    assert selected(session).chains[0].depth == .67
    session.command("undo")
    assert session.document.guiding_surface == before
    session.command("redo")
    recipe = capture_recipe(session, tmp_path)
    node = GuideBuildTree.read(recipe).nodes[-1]
    assert len(node.bridges) == 1 and len(node.slots) == 2
    assert storage.project_version(session.document) == storage.CHAIN_VERSION
    check_reopen(session, tmp_path)


def check_reopen(session, tmp_path):
    for ext in (".anthroforge", ".anthroforgex"):
        path = tmp_path / ("chains" + ext)
        storage.write_package(path, session.document, session.resources)
        doc, _ = storage.read_package(path, session.engine)
        assert doc.guiding_surface.draft_settings == session.document.guiding_surface.draft_settings


def test_invalid_overrides_preserve_the_original(session, fan):
    guide = session.document.guiding_surface
    with pytest.raises(ValueError, match="project changed"):
        session.command("guide.chains.configure", **(fan | {"revision": -1}))
    fan["chains"][1]["members"] = fan["chains"][0]["members"]
    with pytest.raises(ValueError, match="share bones"):
        session.command("guide.chains.configure", **fan)
    assert session.document.guiding_surface == guide


def test_cannot_remove_a_read_only_path_from_the_editor(session, fan):
    other = add_graph(session, "capsule", parent=fan["root"], label="Third")
    session.wait()
    fan["revision"] = session.document.revision
    rows = [dict(members=[other], depth=.5, connect=True), *fan["chains"]]
    group = session.command("guide.chains.configure", **(fan | dict(chains=rows)))
    members = tuple(e.id for e in session.document.entities if e.id != other)
    focus = replace(session.workspace, focused=True, members=members)
    session.document = replace(session.document, workspaces=(focus,))
    fan.update(batch_id=group, revision=session.document.revision)
    with pytest.raises(ValueError, match="read-only"):
        session.command("guide.chains.configure", **fan)
    assert len(selected(session).chains) == 3


@pytest.mark.parametrize("slot", [True, 1.0])
def test_bridge_references_require_integer_slot_ids(session, fan, tmp_path, slot):
    session.command("guide.chains.configure", **fan)
    recipe = capture_recipe(session, tmp_path)
    recipe["operations"][-1]["bridges"][0][0]["slots"] = [slot]
    with pytest.raises(ValueError, match="bridge hull indices"):
        GuideBuildTree.read(recipe)


def test_clear_keeps_batch_and_previous_readers_can_open_ordinary_batches(session, fan):
    key = session.command("guide.chains.configure", **fan)
    before = selected(session)
    session.command("guide.chains.clear", batch_id=key, revision=session.document.revision)
    assert selected(session) == replace(before, chains=())
    record = session.document.guiding_surface.draft_settings.configuration("AVBD")
    assert "chains" not in record.values()["batches"][0]
    assert storage.project_version(session.document) == storage.BATCH_VERSION
    session.command("undo")
    assert selected(session) == before


def test_custom_order_and_extent_change_checkpoint_identity(session, fan, tmp_path):
    from anthroforge.application.skin_avbd_identity import prefixes

    group = session.command("guide.chains.configure", **fan)
    capture_recipe(session, tmp_path)
    old = prefixes(tmp_path, "worker")[0]
    first, second = fan["chains"]
    fan["chains"] = [second | dict(connect=True, depth=.8), first | dict(connect=False)]
    fan.update(batch_id=group, revision=session.document.revision)
    session.command("guide.chains.configure", **fan)
    capture_recipe(session, tmp_path)
    changed = prefixes(tmp_path, "worker")[0]
    assert old[:-1] == changed[:-1] and old[-1] != changed[-1]
    assert selected(session).chains[0].members == second["members"]


def test_fill_can_replace_an_unconfigured_legacy_region(session, fan, tmp_path):
    session.command("skin.contributor.configure", owner=fan["root"], values={"build_mode": "FILL"})
    fan["revision"] = session.document.revision
    session.command("guide.chains.configure", **fan)
    recipe = capture_recipe(session, tmp_path)
    node = recipe["operations"][-1]
    assert len(node["bridges"]) == 1
    node["bridges"][0][0]["slots"] = [0]
    with pytest.raises(ValueError, match="bridge hull"):
        GuideBuildTree.read(recipe)
