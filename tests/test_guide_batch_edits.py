"""Transitions that previously stranded assignments or changed the visible target."""
from dataclasses import replace

import pytest

from anthroforge.application import guide_batch_queries, storage
from anthroforge.application import skin_builder_configuration as builders
from anthroforge.core import guide_passes
from anthroforge.core.skin_avbd_settings import decode
from anthroforge.core.skin_draft import AppliedDraftConfiguration
from tests.graph_fixtures import add_graph
from tests.test_guide_batches import assign, create, selected
from tests.test_scp_skin_policy import capture_recipe
from tests.test_skin_jobs import mock_builder


@pytest.fixture(autouse=True)
def bounded(monkeypatch):
    mock_builder(monkeypatch)


def standalone(session, parent, owner):
    key = session.command("guide.pass.create", parent=parent)
    session.command("guide.pass.assign", member=owner, pass_id=key)
    return key


def test_move_two_default_named_passes_into_one_batch(session, assembly):
    root, arm = assembly
    ulna = add_graph(session, "small_box", arm, "Ulna")
    first = standalone(session, root, arm)
    second = standalone(session, arm, ulna)
    key = create(session, arm)
    assign(session, key, ulna)
    rows = selected(session).passes
    assert [(p.id, p.label) for p in rows] == [(first, "Pass 1"), (second, "Pass 2")]
    assert rows[1].members == (ulna,)
    session.command("undo")
    assert session.document.guiding_surface.combined_passes[0].id == second
    session.command("redo")
    assert selected(session).passes == rows


@pytest.mark.parametrize("delete", [False, True])
def test_restore_next_to_another_pass_with_the_same_name(session, assembly, delete):
    root, owner = assembly
    sibling = add_graph(session, "small_box", root, "Sibling")
    incoming = standalone(session, root, owner)
    key = create(session, owner)
    existing = standalone(session, root, sibling)
    if delete:
        session.command("guide.batch.delete", batch_id=key)
    else:
        session.command("guide.batch.release", member=owner)
    rows = session.document.guiding_surface.combined_passes
    assert [(p.id, p.label) for p in rows] == [(existing, "Pass 1"), (incoming, "Pass 2")]
    session.command("undo")
    assert selected(session).passes[0].id == incoming


def test_rejected_names_identify_conflict_and_do_not_edit(session, assembly):
    key = create(session, assembly[0])
    session.command("guide.batch.pass.create", batch_id=key, label="Arm")
    before = session.document
    with pytest.raises(ValueError, match="Hands"):
        session.command("guide.batch.create", label=" Hands ")
    with pytest.raises(ValueError, match="Arm"):
        session.command("guide.batch.pass.create", batch_id=key, label=" Arm ")
    assert session.document == before


def mirror(session, root, enabled):
    session.command("mirror.configure", target=root, enabled=enabled, shift=2)
    session.wait()


def grouped(session, root, owner, split):
    mirror(session, root, True)
    key = create(session, owner)
    hull = owner
    if split:
        hull = session.command("guide.batch.pass.create", batch_id=key, label="Arm",
                               members=[owner], separate=True)
    session.command("guide.batch.remesh", batch_id=key, hull=hull, group="Original")
    session.command("guide.batch.remesh", batch_id=key, hull=hull, instance=root, group="Mirror")
    return hull


@pytest.mark.parametrize("split", [False, True])
def test_mirror_removal_reconciles_only_lost_hulls(session, assembly, tmp_path, split):
    root, owner = assembly
    hull = grouped(session, root, owner, split)
    mirror(session, root, False)
    assert selected(session).group(hull, "") == "Original"
    assert selected(session).group(hull, root) == ""
    capture_recipe(session, tmp_path)
    session.command("undo")
    assert selected(session).group(hull, root) == "Mirror"
    session.command("redo")
    assert selected(session).group(hull, root) == ""
    mirror(session, root, True)
    assert selected(session).group(hull, root) == ""


def applied(session):
    guide = session.document.guiding_surface
    record = AppliedDraftConfiguration(guide.draft_settings.configuration(), 1)
    session.replace_document(guiding_surface=replace(guide, applied_draft=record))


def test_removing_the_last_applied_batch_is_visible_until_rebuild(session, assembly):
    key = create(session, assembly[0])
    applied(session)
    session.command("guide.batch.delete", batch_id=key)
    assert guide_batch_queries.summary(session) == {"batches": [], "removed_batches": ["Hands"]}
    session.command("undo")
    assert guide_batch_queries.summary(session)["removed_batches"] == []
    session.command("redo")
    applied(session)
    assert guide_batch_queries.summary(session)["removed_batches"] == []


def test_preserve_custom_pass_label_and_existing_suffixes():
    used = {"Rib 12", "Rib 12 (2)", "Pass 1", "Pass 2"}
    assert guide_passes.available_name("Rib 12", used) == "Rib 12 (3)"
    assert guide_passes.available_name("Pass 1", used) == "Pass 3"


def test_edit_keeps_pass_order_and_identity(session, assembly):
    key = create(session, assembly[0])
    first = session.command("guide.batch.pass.create", batch_id=key, label="First")
    second = session.command("guide.batch.pass.create", batch_id=key, label="Second")
    session.command("guide.batch.pass.configure", batch_id=key, pass_id=first, separate=True)
    rows = selected(session).passes
    assert [(p.id, p.separate) for p in rows] == [(first, True), (second, False)]


def test_lost_mirror_does_not_activate_pending_settings(session, assembly, tmp_path):
    root, owner = assembly
    grouped(session, root, owner, False)
    applied(session)
    session.command("guide.batch.configure", batch_id=selected(session).id, surface={"edge": 4.2})
    mirror(session, root, False)
    path = tmp_path / "mirror.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    loaded, _ = storage.read_package(path, session.engine)
    active = decode(builders.automatic(loaded.guiding_surface)).batches[0]
    draft = builders.decode(loaded.guiding_surface).batches[0]
    assert active.surface.edge == 4.6 and draft.surface.edge == 4.2
    assert active.groups == draft.groups
    assert [(row.instance, row.group) for row in active.groups] == [("", "Original")]


def test_stale_assignment_can_be_cleared_but_not_reassigned(session, assembly, tmp_path):
    root, owner = assembly
    grouped(session, root, owner, False)
    original = session.document.guiding_surface
    mirror(session, root, False)
    session.replace_document(guiding_surface=original)
    request = dict(batch_id=selected(session).id, hull=owner, instance=root)
    assert session.command("guide.batch.list")[0]["missing"][0]["group"] == "Mirror"
    with pytest.raises(ValueError, match="missing hull"):
        capture_recipe(session, tmp_path)
    with pytest.raises(ValueError, match="complete hull"):
        session.command("guide.batch.remesh", **request, group="Invalid")
    session.command("guide.batch.remesh", **request, group="")
    assert session.command("guide.batch.list")[0]["missing"] == []
    capture_recipe(session, tmp_path)
