"""Layer-zero grouping from commands through worker recipes and applied state."""
from dataclasses import replace

import pytest

from anthroforge.application import guide_batch_operations as edits
from anthroforge.application import skin_builder_configuration as builders
from anthroforge.application import skin_job_intents, storage
from anthroforge.core import guide_batch_copy
from anthroforge.core import guide_batches as model
from anthroforge.core.skin_avbd_settings import decode
from tests.graph_fixtures import add_graph
from tests.test_scp_skin_policy import capture_recipe, change
from tests.test_skin_jobs import mock_builder


@pytest.fixture(autouse=True)
def bounded(monkeypatch):
    mock_builder(monkeypatch)


def create(s, owner, label="Hands"):
    return s.command("guide.batch.create", label=label, member=owner, preset=label)


def assign(s, key, owner):
    s.command("guide.batch.assign", batch_id=key, member=owner)


def selected(s, index=0):
    return edits.config(s.document.guiding_surface).batches[index]


def test_root_and_child_share_a_single_terminal_solve(session, assembly, tmp_path):
    root, child = assembly
    key = create(session, root)
    change(session, root, patch_remesh_density=4)
    assign(session, key, child)
    recipe = capture_recipe(session, tmp_path)
    node, = recipe["operations"]
    assert node["batch"]["frames"] == 18 and node["batch"]["edge"] == 4.6
    assert len(node["patches"]) == 2 and node["key"] == "batch/" + key
    assert recipe["bones"][0]["patch_remesh_density"] == 4
    assert all(len(row["raw_digest"]) == 64 for row in recipe["bones"])
    assert (tmp_path / "raw.bin").is_file()


def test_pending_configuration_is_explicit_and_undoable(session, assembly):
    key = create(session, assembly[0])
    guide = session.document.guiding_surface
    assert not decode(builders.automatic(guide)).batches
    for stage in ("construction", "envelope", "reference"):
        assert not decode(skin_job_intents.capture(session, stage).configuration).batches
    assert decode(skin_job_intents.capture(session, "scp_guide").configuration).batches[0].id == key
    session.command("guide.batch.configure", batch_id=key, surface={"edge": 4.2})
    assert session.command("guide.batch.list")[0]["modified"]
    session.command("guide.batch.configure", batch_id=key, preset="Feet")
    assert selected(session).surface == model.preset("Feet")
    session.command("undo")
    assert selected(session).surface.edge == 4.2


def test_persistence(session, assembly, tmp_path):
    root, child = assembly
    p = session.command("guide.pass.create", parent=root)
    session.command("guide.pass.assign", member=child, pass_id=p)
    create(session, child)
    guide = session.document.guiding_surface
    assert not guide.combined_passes and guide.prior_passes[0].id == p
    assert storage.project_version(session.document) == storage.GUIDE_VERSION
    path = tmp_path / "batches.anthroforge"
    session.command("save", path=str(path), blocked_policy="wait")
    loaded, _ = storage.read_package(path, session.engine)
    assert loaded.guiding_surface.draft_settings == guide.draft_settings
    assert loaded.guiding_surface.prior_passes == session.document.guiding_surface.prior_passes
    assert not loaded.guiding_surface.layers[0].stage.asset


def test_move_entire_pass_and_restore_compatible_standalone(session, assembly):
    root, child = assembly
    p = session.command("guide.pass.create", parent=root)
    session.command("guide.pass.assign", member=child, pass_id=p)
    first = create(session, child)
    session.command("guide.batch.remesh", batch_id=first, hull=p, group="Palm")
    second = create(session, root, "Feet")
    assign(session, second, child)
    assert selected(session, 1).passes[0].id == p and not selected(session, 1).groups
    session.command("undo")
    assert selected(session).group(p, "") == "Palm"
    session.command("guide.batch.delete", batch_id=first)
    assert session.document.guiding_surface.combined_passes[0].member_ids == (child,)


def test_conflict_is_atomic_and_dissolving_preserves_groups(session, assembly):
    root, child = assembly
    key = create(session, root)
    assign(session, key, child)
    session.command("guide.batch.remesh", batch_id=key, hull=root, group="Only")
    values = dict(batch_id=key, label="Bones", members=[root, child])
    with pytest.raises(ValueError, match="Automatic"):
        session.command("guide.batch.pass.create", **values)
    assert not selected(session).passes and selected(session).group(root, "") == "Only"
    p = session.command("guide.batch.pass.create", **values, group="Together")
    session.command("guide.batch.pass.delete", batch_id=key, pass_id=p)
    assert [selected(session).group(k, "") for k in assembly] == ["Together"] * 2


def test_external_dependency_cycle_is_diagnosed_at_build(session, assembly, tmp_path):
    root, middle = assembly
    key = create(session, root)
    end = add_graph(session, "small_box", middle)
    assert selected(session).members == (root,)
    assign(session, key, end)
    with pytest.raises(ValueError, match="Cyclic.*Hands"):
        capture_recipe(session, tmp_path)


def test_edit_one_member_and_reject_stale_target(session, assembly):
    root, child = assembly
    key = create(session, root)
    assign(session, key, child)
    session.command("guide.batch.pass.create", batch_id=key, label="All", members=list(assembly))
    expected = session.command("guide.batch.options", member=child)["expected"]
    change(session, child, build_mode="FILL")
    assert selected(session).passes[0].members == (root,)
    with pytest.raises(ValueError, match="assignment changed"):
        session.command("guide.batch.assign", batch_id=key, member=child, expected=expected)
    session.command("undo")
    assert selected(session).passes[0].members == (root, child)


def test_matching_mirror_rules_required_only_on_split(session, assembly, tmp_path):
    root, child = assembly
    session.command("mirror.configure", target=root, enabled=True, shift=2)
    session.wait()
    key = create(session, root)
    assign(session, key, child)
    p = session.command("guide.batch.pass.create", batch_id=key, label="All", members=list(assembly))
    assert len(capture_recipe(session, tmp_path)["operations"][0]["patches"]) == 1
    session.command("guide.batch.pass.configure", batch_id=key, pass_id=p, separate=True)
    with pytest.raises(ValueError, match="lacks mirrors"):
        capture_recipe(session, tmp_path)


def test_complete_copy_remaps_rule_and_partial_copy_reports_omission(session, assembly):
    key = create(session, assembly[0])
    assign(session, key, assembly[1])
    item = selected(session)
    item = replace(item, groups=(model.Assignment(assembly[1], assembly[0], "Right"),))
    ids = dict(zip(assembly, ("new", "copied"), strict=True))
    copy = guide_batch_copy.copy_batch(item, ids, {"Hands"})
    assert copy.id != key and copy.label == "Hands 2"
    assert copy.group("copied", "new") == "Right"
    assert guide_batch_copy.incomplete((item,), {assembly[1]: "copy"}) == [item]


@pytest.mark.parametrize("field,value", [("edge", 0), ("pitch", -1), ("level", 1), ("iterations", 1.5)])
def test_invalid_surface_values(field, value):
    with pytest.raises(ValueError):
        model.Surface(**{field: value})


def test_release_cross_parent_pass_dissolves_it_and_undo_restores_it(session, assembly):
    key = create(session, assembly[0])
    assign(session, key, assembly[1])
    p = session.command("guide.batch.pass.create", batch_id=key, label="Both", members=list(assembly))
    options = session.command("guide.batch.options", member=assembly[0])
    assert options["dissolve"]
    session.command("guide.batch.release", member=assembly[0], expected=options["expected"])
    assert not selected(session).members and not session.document.guiding_surface.combined_passes
    session.command("undo")
    assert selected(session).passes[0].id == p


def test_mixed_order_and_intermediate_stop(session, assembly, tmp_path):
    root, middle = assembly
    last = add_graph(session, "small_box", middle)
    first = create(session, root)
    second = create(session, last, "Feet")
    before, individual, after = capture_recipe(session, tmp_path)["operations"]
    assert before["key"] == "batch/" + first and before["batch"]["frames"] == 0
    assert individual["required"] == before["key"] and individual["batch"] is None
    assert after["key"] == "batch/" + second and after["required"] == middle
    assert after["batch"]["frames"] == 18


def test_slots_preserved_on_retry(session, assembly):
    runtime = session.skin_pipeline
    intent = replace(skin_job_intents.capture(session, "scp_guide"), contact_cache_slots=65536)
    runtime.retry_intent = intent
    runtime.pending_config = intent.configuration
    runtime.failed_stage = "scp_guide"
    retried = runtime.dispatch_intent("scp_guide", intent.configuration)
    assert retried.contact_cache_slots == 65536 and retried.operation == "blocked"
