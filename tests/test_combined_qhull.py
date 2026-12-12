"""Authored relationships, numerical execution boundaries and physical supports."""

import json
from dataclasses import replace
from types import SimpleNamespace
from zipfile import ZipFile

import numpy as np
import pytest

from anthroforge.application import guide_build_plan, skin_avbd_identity, storage
from anthroforge.avbd_runtime import build_tree, hull_patch
from anthroforge.core.guide_passes import CombinedPass, remap
from tests.graph_fixtures import add_graph
from tests.test_scp_skin_policy import capture_recipe, change
from tests.test_skin_jobs import mock_builder


@pytest.fixture(autouse=True)
def bounded(monkeypatch):
    mock_builder(monkeypatch)


def assign(session, member, target):
    session.command("guide.pass.assign", member=member, pass_id=target)


def current(session, member):
    return session.command("guide.pass.options", member=member)["current"]


def test_pass_eligibility_and_move(session, assembly):
    root, member = assembly
    child = add_graph(session, "small_box", member)
    assert not session.command("guide.pass.options", member=member)["choices"]
    a, b = [session.command("guide.pass.create", parent=root) for _ in range(2)]
    assert not session.command("guide.pass.options", member=child)["choices"]
    with pytest.raises(ValueError, match="direct child"):
        assign(session, child, a)
    assign(session, member, a)
    assign(session, member, a)
    assign(session, member, b)
    session.command("undo")
    assert current(session, member) == a
    session.command("undo")
    assert not current(session, member)


def test_removal_and_history(session, assembly):
    root, member = assembly
    p = session.command("guide.pass.create", parent=root, label="Chest")
    assign(session, member, p)
    session.command("guide.pass.remove", member=member, pass_id=p)
    assert not current(session, member)
    session.command("undo")
    session.command("guide.pass.delete", pass_id=p)
    assert not session.command("guide.pass.list")
    session.command("undo")
    assert current(session, member) == p
    session.command("redo")
    assert not current(session, member)


def test_reparent_and_undo(session, assembly):
    root, member = assembly
    sibling = add_graph(session, "small_box", root)
    p = session.command("guide.pass.create", parent=root)
    assign(session, member, p)
    session.command("scp.reparent", entity=member, parent=sibling)
    assert not session.command("guide.pass.list")[0]["members"]
    session.command("undo")
    assert current(session, member) == p


@pytest.mark.parametrize("suffix,version", [("anthroforge", 18), ("anthroforgex", 19)])
def test_project_formats(session, assembly, tmp_path, suffix, version):
    root, member = assembly
    p = session.command("guide.pass.create", parent=root)
    assign(session, member, p)
    session.wait()
    path = tmp_path / f"test.{suffix}"
    storage.atomic_save(path, session.document, session.resources)
    with ZipFile(path) as archive:
        assert json.loads(archive.read("manifest.json"))["version"] == version
    doc, _ = storage.read_package(path, session.engine)
    assert doc.guiding_surface.combined_passes == session.document.guiding_surface.combined_passes
    assert doc.entity(member).parent == root


def test_duplicate_members_rejected(session, assembly):
    root, member = assembly
    first = CombinedPass("one", root, "A", (member,))
    second = replace(first, id="two", label="B")
    guide = replace(session.document.guiding_surface, combined_passes=(first, second))
    with pytest.raises(ValueError, match="only one"):
        replace(session.document, guiding_surface=guide)
    assert not remap((first,), {root: "dst"}, lambda _: "id")
    copied = remap((first,), {root: "dst", member: "r"}, lambda _: "id")
    assert copied == (CombinedPass("id", "dst", "A", ("r",)),)


def test_generated_mirrors_and_density(session, assembly, tmp_path):
    root, child = assembly
    other = add_graph(session, "box", root)
    session.command("mirror.configure", target=root, enabled=True, shift=2)
    session.wait()
    change(session, child, patch_remesh_density=2.5)
    p = session.command("guide.pass.create", parent=root)
    for key in (child, other):
        assign(session, key, p)
    recipe = capture_recipe(session, tmp_path)
    assert recipe["operations"][1]["patches"] == [{"slots": [1, 2, 3, 4]}]
    assert [r["patch_remesh_density"] for r in recipe["bones"][1:]] == [2.5] * 4
    assert session.command("guide.pass.list")[0]["physical"] == 4


def compile_tree(members, extra=()):
    pairs = (("spine", ""), ("shoulder", "spine"), ("r1", "spine"), ("a", "r1"),
             ("r2", "spine"), ("b", "r2"), ("sternum", "spine"), ("c", "sternum"), ("r3", "spine"))
    passes = (CombinedPass("p", "spine", "Chest", members), *extra)
    entities = [SimpleNamespace(id=k, parent=parent) for k, parent in pairs]
    doc = SimpleNamespace(entities=entities, guiding_surface=SimpleNamespace(combined_passes=passes))
    rows = [dict(id=k+i, source=dict(kind="SCP", owner=k, instance=i), route="follow")
            for k, parent in pairs for i in (("", "m") if k.startswith("r") else ("",))]
    physical, tree = guide_build_plan.compile_plan(doc, rows, {})
    return dict(bones=physical, **tree)


def test_tree_reuses_until_the_first_affected_operation():
    members = ("r1", "r2", "sternum")
    recipe = compile_tree(members)
    tree = build_tree.GuideBuildTree.read(recipe)
    assert [n.key for n in tree.nodes[:6]] == ["spine", "shoulder", "pass/p", "a", "b", "c"]
    assert [n.required for n in tree.nodes[2:6]] == ["spine", "pass/p", "pass/p", "pass/p"]
    assert tree.nodes[2].slots == (2, 3, 4, 5, 6)
    longer = compile_tree((*members, "r3"))
    assert len(build_tree.GuideBuildTree.read(longer).nodes[2].slots) == 7
    before, after = map(prefixes, (recipe, longer))
    assert before[:2] == after[:2] and before[2] != after[2]
    recipe["bones"][8]["settings"] = {"change": True}
    assert before[:4] == prefixes(recipe)[:4] and before[4] != prefixes(recipe)[4]


def prefixes(recipe):
    return skin_avbd_identity.enclosure_prefixes(recipe, [r["id"] for r in recipe["bones"]], "seed")


def test_nested_and_disjoint_passes():
    extra = (CombinedPass("q", "spine", "Other", ("r2", "r3")), CombinedPass("inner", "r1", "A", ("a",)))
    recipe = compile_tree(("r1", "sternum"), extra)
    nodes = {n.key: n.required for n in build_tree.GuideBuildTree.read(recipe).nodes}
    assert nodes["pass/inner"] == nodes["c"] == "pass/p"
    assert nodes["b"] == "pass/q"
    assert nodes["pass/p"] == nodes["pass/q"] == "spine"


def test_no_authoring_metadata_or_partial_resume():
    recipe = dict(protocol=build_tree.PROTOCOL, bones=[dict(id=k) for k in "abc"],
                  operations=[dict(key="0", required="", patches=[dict(slots=[0])], allow_alias=True),
                              dict(key="1", required="0", patches=[dict(slots=[1, 2])], allow_alias=False)])
    tree = build_tree.GuideBuildTree.read(recipe)
    state = dict(completed=2, key="1", rows=[dict(entity=k) for k in "ab"])
    with pytest.raises(ValueError, match="coverage"):
        build_tree.verify_cursor(tree, state, recipe["bones"])
    state["rows"].append(dict(entity="c"))
    assert build_tree.verify_cursor(tree, state, recipe["bones"]) == 2
    with pytest.raises(ValueError, match="protocol"):
        build_tree.GuideBuildTree.read(recipe | {"protocol": 6})


def test_coplanar_facets_retain_only_geometric_support():
    vertices = np.array([[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], dtype=float)
    cones = np.linalg.inv(vertices[[[0, 1, 2], [0, 2, 3]]])
    rays = np.array([[0.8, 0.2, 1], [0.2, 0.8, 1], [0.5, 0.5, 1]])
    masks = np.array([[3, 0], [2, 1]], dtype="<u8")
    assert hull_patch.ray_masks(rays, cones, masks).tolist() == [[3, 0], [2, 1], [3, 1]]


def test_duplicate_points_union_physical_bits_across_words():
    pieces = [(np.ones((1, 3)), None)] * 2
    _, owners = hull_patch.input_masks(pieces, (2, 65))
    assert owners.tolist() == [[4, 2], [4, 2]]
