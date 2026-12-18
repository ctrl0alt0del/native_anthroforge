"""Ordered content prefixes and failed-worker resources survive real job publication."""

import json
import shutil
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from anthroforge.application import skin_avbd, skin_avbd_capture, skin_avbd_memory, skin_evaluation
from anthroforge.application import skin_avbd_checkpoints as checkpoints
from anthroforge.application import skin_avbd_identity as identity
from anthroforge.application import skin_checkpoint_assets as assets
from anthroforge.application.skin_draft_build import CheckpointFailure, DraftOutput, DraftRequest
from anthroforge.avbd_runtime.displacements import surface_files
from anthroforge.core.skin_checkpoints import Checkpoint
from tests.test_skin_jobs import imported


def captures(folder, bones=("a", "b"), tissues=("c", "d")):
    folder.mkdir()
    mesh = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=float), np.array([[0, 1, 2]]), 0
    skin_avbd_capture.write_meshes(folder / "bones.bin", [mesh for _ in bones])
    np.array([0, 0, 0, 1], dtype="<f8").tofile(folder / "frame.bin")
    rows = [dict(id=v, name=f"bone-{i}", mesh_index=i) for i, v in enumerate(bones)]
    muscles = [dict(id=v, name=f"tissue-{i}", assets=f"tissue-{i}") for i, v in enumerate(tissues)]
    for row in muscles:
        (folder / row["assets"]).mkdir()
        for name in ("base", "muscle"):
            skin_avbd_capture.write_meshes(folder / row["assets"] / (name + ".bin"), [mesh])
    write_recipe(folder, rows, muscles)
    return identity.prefixes(folder, "runtime")


def write_recipe(folder, rows, muscles):
    from anthroforge.avbd_runtime.build_tree import PROTOCOL

    operations = [dict(key=r["id"], required="", patches=[dict(slots=[i])], allow_alias=True)
                  for i, r in enumerate(rows)]
    recipe = dict(protocol=PROTOCOL, operations=operations, bones=rows, muscles=muscles)
    (folder / "recipe.json").write_text(json.dumps(recipe))


def bundle(kind, source, prefix, durable=True):
    state = dict(kind=kind)
    if kind == "ENCLOSURE" and source in ("a", "b"):
        count = 1 if source == "a" else 2
        state.update(completed=count, key=source, rows=[dict(entity=k) for k in "ab"[:count]])
    asset = assets.create({"warm.bin": b"accepted"}, state)
    return assets.Bundle(
        Checkpoint("AVBD", checkpoints.VERSION, kind, source, prefix, asset.digest, durable), asset
    )


def test_early_geometry_change_invalidates_the_whole_later_prefix(tmp_path):
    folder = tmp_path / "inputs"
    before = captures(folder)
    values = bytearray((folder / "bones.bin").read_bytes())
    values[20:28] = np.array([0.5], dtype="<f8").tobytes()
    (folder / "bones.bin").write_bytes(values)
    after = identity.prefixes(folder, "runtime")
    assert all(
        a != b for a, b in zip((*before[0], *before[1]), (*after[0], *after[1]), strict=True)
    )
    assert identity.prefixes(folder, "changed-runtime")[0][0] != after[0][0]


def test_appended_vcp_reuses_combined_prefix_but_earlier_edit_replays_skeleton(tmp_path):
    old = captures(tmp_path / "old", tissues=("c",))
    new = captures(tmp_path / "new")
    record = bundle("DISPLACEMENT", "c", old[1][-1]).checkpoint
    assert old[0] == new[0] and old[1] == new[1][:1]
    assert checkpoints.latest_tissue((record,), new[1]) == record
    changed = captures(tmp_path / "changed", tissues=("different", "d"))
    assert checkpoints.latest_tissue((record,), changed[1]) is None


def test_prepare_restores_only_last_complete_scp_and_combined_vcp(tmp_path, monkeypatch):
    folder = tmp_path / "inputs"
    bones, tissues = captures(folder)
    bundles = [bundle("ENCLOSURE", key, p) for key, p in zip(("a", "b"), bones, strict=True)]
    bundles.append(bundle("DISPLACEMENT", "d", tissues[-1]))
    monkeypatch.setattr(identity, "runtime", lambda root: "runtime")
    skin = SimpleNamespace(checkpoints=tuple(b.checkpoint for b in bundles))
    resources = SimpleNamespace(skin={b.asset.digest: b.asset for b in bundles})
    request = SimpleNamespace(document=SimpleNamespace(guiding_surface=skin), resources=resources)
    _, kept = checkpoints.prepare(folder, request, tmp_path)
    assert len(kept) == 3
    assert {p.name for p in folder.glob("resume-*")} == {"resume-ENCLOSURE", "resume-DISPLACEMENT"}


def test_failed_append_keeps_prior_durable_and_latest_transient_vcp():
    previous = bundle("DISPLACEMENT", "c", "a" * 64)
    transient = bundle("DISPLACEMENT", "d", "b" * 64, False)
    assert checkpoints.tissue_retention([previous, transient], False) == (previous, transient)
    successful = checkpoints.tissue_retention([previous, transient], True)
    assert len(successful) == 1 and successful[0].checkpoint.durable


def failed_stage(checkpoint):
    def build(request):
        raise CheckpointFailure(ValueError("later stage failed"), (checkpoint,))

    return build


def install_builder(monkeypatch, build):
    monkeypatch.setitem(
        skin_evaluation.BUILDERS, "AVBD", replace(skin_evaluation.BUILDERS["AVBD"], build=build)
    )


def test_partial_checkpoint_publishes_without_promoting_builder_or_replacing_draft(
    session, monkeypatch
):
    owner = imported(session, monkeypatch)
    before = session.document.guiding_surface
    accepted = bundle("ENCLOSURE", owner, "a" * 64)
    install_builder(monkeypatch, failed_stage(accepted))
    session.command("guide.checkpoint.build", checkpoint=before.layers[0].id)
    session.wait()
    skin = session.document.guiding_surface
    assert skin.layers == before.layers and skin.applied_draft == before.applied_draft
    assert skin.checkpoints == (accepted.checkpoint,)
    assert accepted.asset.digest in session.resources.skin
    session.command("undo")
    assert session.document.guiding_surface.checkpoints == before.checkpoints


def successful_stage(request):
    checkpoint = bundle("ENCLOSURE", request.capture.sources[0].identity.owner, "a" * 64)
    return DraftOutput(request.capture.sources[0].mesh, {}, (checkpoint,))


def test_successful_checkpoint_is_retained_by_undo_redo_and_owned_resources(session, monkeypatch):
    imported(session, monkeypatch)
    install_builder(monkeypatch, successful_stage)
    session.command("guide.checkpoint.build",
        checkpoint=session.document.guiding_surface.layers[0].id)
    session.wait()
    accepted = session.document.guiding_surface
    session.command("undo")
    assert not session.document.guiding_surface.checkpoints
    session.command("redo")
    session.wait()
    assert session.document.guiding_surface == accepted
    assert all(c.resource in session.resources.skin for c in accepted.checkpoints)


def test_checkpoint_receipt_cannot_escape_owned_worker_directory(tmp_path):
    with pytest.raises(ValueError, match="inside"):
        checkpoints.owned_file(tmp_path, "../foreign.bin")


def regional_material(tmp_path):
    names = (
        "latest.bin",
        "faces.bin",
        "validated/latest.bin",
        "validated/faces.bin",
        "solve/relaxation/rest.bin",
        "regions/limb-labels.bin",
        "regions/limb-corners.bin",
    )
    for name in names:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"owned")
    return names


def test_vcp_checkpoint_retains_regional_material_and_rejects_partial_state(tmp_path):
    names = regional_material(tmp_path)
    assert set(surface_files(tmp_path)) == {"skin/" + name for name in names}
    (tmp_path / "solve/relaxation/rest.bin").unlink()
    with pytest.raises(ValueError, match="material checkpoint"):
        surface_files(tmp_path)


def test_packaged_adapter_imports_without_top_level_source_package(tmp_path):
    source = Path(__file__).parents[1] / "src/anthroforge/avbd_runtime"
    target = tmp_path / "anthroforge/avbd_runtime"
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__"))
    result = subprocess.run(
        [sys.executable, "-I", str(target / "bootstrap.py"), "--help"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert "runtime" in result.stdout and "folder" in result.stdout


def test_runtime_environment_version_change_invalidates_checkpoint_identity(tmp_path):
    folder = tmp_path / ".venv/Lib/site-packages/numerical-1.dist-info"
    folder.mkdir(parents=True)
    metadata = folder / "METADATA"
    metadata.write_text("Version: 1")
    before = identity.runtime(tmp_path)
    metadata.write_text("Version: 20")
    assert identity.runtime(tmp_path) != before


@pytest.mark.parametrize(
    ("override", "expected"),
    [({}, 4096), ({"contact_cache_slots": 0}, 0), ({"contact_cache_slots": 2048}, 2048)],
)
def test_guide_build_cache_override(session, monkeypatch, override, expected):
    imported(session, monkeypatch)
    session.command("preferences.set", contact_cache_slots=4096)
    captured = []

    def builder(request):
        captured.append(request.contact_cache_slots)
        return successful_stage(request)

    install_builder(monkeypatch, builder)
    session.command("guide.checkpoint.build",
        checkpoint=session.document.guiding_surface.layers[0].id, **override)
    session.wait()
    assert captured == [expected]
    assert session.preferences.value.contact_cache_slots == 4096


def fail_extension(request, attempts, reason):
    folder = request.log.parent
    recipe = json.loads((folder / "recipe.json").read_text())
    attempts.append(recipe["contact_cache_slots"])
    key = recipe["operations"][0]["key"]
    output = folder / "output"
    output.mkdir()
    (output / "failed-node.json").write_text(json.dumps(key))
    failure = dict(accepted=False, error=f"Guide extension {key}: {reason}")
    (output / "result.json").write_text(json.dumps(failure))
    return 1


def failed_extension_job(session, monkeypatch, reason, slots):
    owner = imported(session, monkeypatch)
    attempts, before = [], session.document.guiding_surface.layers
    install_builder(monkeypatch, skin_avbd.build)
    monkeypatch.setattr(skin_avbd, "runtime", lambda: (Path(), Path()))
    monkeypatch.setattr(identity, "runtime", lambda _: "test")
    monkeypatch.setattr(skin_avbd.process, "run",
                        lambda _, job, __: fail_extension(job, attempts, reason))
    key = session.command("guide.checkpoint.build",
        checkpoint=session.document.guiding_surface.layers[0].id, contact_cache_slots=slots)
    session.wait()
    job = session.scheduler.registry.by_id[key]
    assert job.state == "failed" and session.document.guiding_surface.layers == before
    return attempts, job.error, session.document.entity(owner).name


@pytest.mark.parametrize("reason", ["out of memory", "CUDA owned-storage budget exceeded"])
def test_automatic_guide_retries_only_one_exhausted_enclosure(session, monkeypatch, reason):
    attempts, error, name = failed_extension_job(session, monkeypatch, reason, 0)
    assert attempts == [0, 2097152], error
    assert reason in error
    assert "memory" in error and name in error and "retry" in error.lower()


@pytest.mark.parametrize("reason,slots", [
    ("folded shell", 0), ("out of memory", 65536), ("CUDA owned-storage budget exceeded", 65536),
    ("CUDA owned-storage budget exceeded during validation", 0),
])
def test_geometry_failure_and_manual_cache_skip_retry(session, monkeypatch, reason, slots):
    attempts, error, _ = failed_extension_job(session, monkeypatch, reason, slots)
    assert attempts == [slots] and reason.lower() in error.lower()


def interrupted(session):
    inputs = session.engine, session.document, session.resources
    request = DraftRequest(*inputs, 0, None, None, skeletal=True)
    saved = bundle("ENCLOSURE", "a", "a" * 64)
    return request, skin_avbd_memory.Exhausted(ValueError("No memory"), (saved,))


def test_retry_only_restores_accepted_checkpoints_in_a_private_snapshot(session):
    request, error = interrupted(session)
    saved, = error.checkpoints
    attempt = Mock(return_value=DraftOutput(None, dict(construction={})))
    output = skin_avbd_memory.retry(request, error, attempt)
    resumed, = attempt.call_args.args
    assert resumed.document.guiding_surface.checkpoints == (saved.checkpoint,)
    assert resumed.resources.skin[saved.checkpoint.resource] is saved.asset
    assert not request.document.guiding_surface.checkpoints
    assert saved.checkpoint.resource not in request.resources.skin
    slots = output.details["construction"]["cache_retry"]["slots"]
    assert slots == resumed.contact_cache_slots == 2097152


def test_retry_does_not_publish_new_layers_as_preexisting(session):
    request, error = interrupted(session)
    fresh, = error.checkpoints
    existing = replace(bundle("ENCLOSURE", "b", "b" * 64), reused=True)
    pending = skin_avbd_memory.Exhausted(ValueError("memory"), (existing, fresh))
    restored = (existing, replace(fresh, reused=True))
    last = bundle("ENCLOSURE", "c", "c" * 64)
    attempt = Mock(return_value=DraftOutput(None, dict(construction={}), (*restored, last)))
    output = skin_avbd_memory.retry(request, pending, attempt)
    assert output.checkpoints == (existing, fresh, last)
    attempt.side_effect = CheckpointFailure(ValueError("stopped"), restored)
    with pytest.raises(CheckpointFailure) as failed:
        skin_avbd_memory.retry(request, pending, attempt)
    assert failed.value.checkpoints == (existing, fresh)


def test_retry_startup_failure_preserves_first_checkpoints(session):
    request, error = interrupted(session)
    with pytest.raises(CheckpointFailure, match="staging") as caught:
        skin_avbd_memory.retry(request, error, Mock(side_effect=OSError("staging")))
    assert caught.value.checkpoints == error.checkpoints


def test_cancelled_worker_never_retries(session):
    request, error = interrupted(session)
    token = skin_avbd_memory.NativeCancellation(session.engine)
    token.set()
    attempt = Mock()
    with pytest.raises(skin_avbd_memory.Exhausted):
        skin_avbd_memory.retry(replace(request, cancel=token.handle), error, attempt)
    attempt.assert_not_called()


@pytest.mark.parametrize("key,receipt", [('""', '{}'), ('"a"', '[]'), ('"a"', '{'), ('{', '{}')])
def test_unreadable_evidence_never_triggers_a_retry(tmp_path, key, receipt):
    (tmp_path / "failed-node.json").write_text(key)
    (tmp_path / "result.json").write_text(receipt)
    assert skin_avbd_memory.exhausted_node(tmp_path) is None


@pytest.mark.parametrize("key", ["mirror/invalid", "other-node"])
def test_retry_requires_a_well_formed_matching_node(tmp_path, key):
    (tmp_path / "failed-node.json").write_text(json.dumps(key))
    identity = key if key.startswith("mirror/") else "different-node"
    result = dict(accepted=False, error=f"Guide extension {identity}: out of memory")
    (tmp_path / "result.json").write_text(json.dumps(result))
    assert skin_avbd_memory.exhausted_node(tmp_path) is None
