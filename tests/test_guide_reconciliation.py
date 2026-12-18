"""Every path needs the same authority to replace an accepted skeletal guide."""

import pytest

from tests.test_guide_attachment_lifecycle import built, move, stage


def test_full_setting_never_grants_build_authority(session, monkeypatch):
    root, calls = built(session, monkeypatch)
    move(session, root, 0.2)
    prior = stage(session)
    session.command("guide.reconciliation.set", mode="FULL")
    session.wait()
    info = session.command("guide.inspect")
    assert info["reconciliation"] == "FULL"
    assert not info["checkpoints"][0]["assignable"]
    move(session, root, 0.2)
    assert len(calls) == 1 and stage(session) == prior
    session.command("guide.checkpoint.build", checkpoint="root")
    session.wait()
    assert len(calls) == 2 and stage(session).attachment != prior.attachment


def test_fast_is_default_and_reuses_reference(session, monkeypatch):
    root, calls = built(session, monkeypatch)
    info = session.command("guide.inspect")
    assert info["reconciliation"] == "FAST"
    assert info["checkpoints"][0]["reference"] == "RigidRBF"
    prior = stage(session)
    move(session, root, 0.3)
    assert stage(session).asset != prior.asset and stage(session).attachment == prior.attachment
    assert session.command("guide.inspect")["checkpoints"][0]["route"] == "RigidRBF"
    data = session.resources.skin[stage(session).data]
    assert b'"method":"RigidRBF"' in data.metadata
    assert len(calls) == 1


@pytest.mark.parametrize("extension", ["anthroforge", "anthroforgex"])
def test_saved_guide_cannot_become_new_after_reopen(session, monkeypatch, tmp_path, extension):
    from anthroforge.application import guide_reconciliation, storage

    built(session, monkeypatch)
    session.command("guide.reconciliation.set", mode="FULL")
    path = tmp_path / ("test." + extension)
    storage.atomic_save(path, session.document, session.resources)
    doc, resources = storage.read_package(path, session.engine)
    assert doc.guiding_surface.reconciliation == "FULL"
    assert doc.guiding_surface.previously_built
    assert guide_reconciliation.route(doc, resources).operation == "blocked"
    assert bool(doc.guiding_surface.layers[0].stage.asset) == (extension == "anthroforgex")


def test_failed_rigidrbf_never_calls_legacy_or_builder(session, monkeypatch):
    from anthroforge.application import guide_attachment_transport as transport
    from anthroforge.application import guide_rigidrbf

    root, calls = built(session, monkeypatch)
    before = stage(session)
    monkeypatch.setattr(transport, "legacy_update", lambda *args: pytest.fail("legacy"))
    monkeypatch.setattr(guide_rigidrbf, "solve", lambda *args: failure())
    move(session, root, .25)
    assert "Rejected candidate" in session.skin_pipeline.reason
    assert before == stage(session) and len(calls) == 1


def failure():
    raise ValueError("Rejected candidate")


def test_unknown_mode_has_no_side_effect(session):
    doc = session.document
    with pytest.raises(ValueError):
        session.command("guide.reconciliation.set", mode="unknown")
    assert doc == session.document


def test_pending_batch_survives_restore_and_blocks_later_pose(session, monkeypatch):
    from tests.test_guide_batches import create

    root, calls = built(session, monkeypatch)
    prior = stage(session)
    create(session, root)
    session.command("guide.reconciliation.set", mode="FULL")
    session.command("guide.reconciliation.set", mode="FAST")
    assert not session.command("guide.inspect")["checkpoints"][0]["assignable"]
    move(session, root, .2)
    assert len(calls) == 1 and stage(session) == prior
    assert "Full rebuild" in session.skin_pipeline.reason


def test_partial_failure_cannot_replace_accepted_prefix(session, monkeypatch):
    from types import SimpleNamespace

    from anthroforge.application import guide_instances, skin_evaluation

    built(session, monkeypatch)
    monkeypatch.setattr(guide_instances, "materialize", lambda *_: pytest.fail("partial"))
    request = SimpleNamespace(document=session.document, skeletal=True, target="root")
    skin_evaluation.publish_prefix(request, SimpleNamespace(checkpoints=(object(),)))


def test_update_export_cannot_build_blocked_guide(session, tmp_path, dense_box_guide):
    from tests.test_skin_reference import build, topology

    bone = topology(session)
    build(session)
    session.command("guide.reconciliation.set", mode="FULL")
    session.command("update_mode", mode="MANUAL")
    move(session, bone, .2)
    path = tmp_path / "blocked.obj"
    with pytest.raises(ValueError, match="Full rebuild"):
        session.command("skin.export", path=str(path), policy="update", wait=True)
    assert not path.exists()


def test_manual_evaluate_and_retry_never_upgrade_to_build(session, monkeypatch):
    root, calls = built(session, monkeypatch)
    session.command("update_mode", mode="MANUAL")
    session.command("guide.reconciliation.set", mode="FULL")
    prior = stage(session)
    move(session, root, .15)
    session.command("evaluate")
    session.wait()
    session.skin_pipeline.retry()
    session.wait()
    assert "Full rebuild" in session.skin_pipeline.reason
    assert len(calls) == 1 and stage(session) == prior


def test_unrecognised_reference_cannot_silently_choose_another_transport(session, monkeypatch):
    from dataclasses import replace

    from anthroforge.application.guide_reconciliation import route

    built(session, monkeypatch)
    guide = session.document.guiding_surface
    stale = replace(guide, layers=(replace(guide.layers[0], rigidrbf=False),))
    doc = replace(session.document, guiding_surface=stale)
    assert route(doc, session.resources).operation == "blocked"


def test_worker_rejects_changed_route_before_evaluation(session, monkeypatch):
    from anthroforge.application import skin_job_intents

    built(session, monkeypatch)
    intent = skin_job_intents.capture(session, "scp_guide", automatic=True)
    session.command("guide.reconciliation.set", mode="FULL")
    with pytest.raises(ValueError, match="Full rebuild"):
        skin_job_intents.require_route(intent, session.document, session.resources)


def test_paint_entry_cannot_replace_a_blocked_guide(session, monkeypatch):
    from types import SimpleNamespace

    from anthroforge.desktop.muscle_paint_entry import PaintEntry

    root, calls = built(session, monkeypatch)
    session.command("guide.reconciliation.set", mode="FULL")
    move(session, root, .2)
    tool = SimpleNamespace(controller=SimpleNamespace(session=session))
    with pytest.raises(ValueError, match="Full rebuild"):
        PaintEntry(tool).prepare()
    assert len(calls) == 1


def test_new_build_does_not_construct_old_preference_method(session, monkeypatch):
    from anthroforge.application import harmonic_guide

    session.preferences.update(guide_update="HARMONIC")
    monkeypatch.setattr(harmonic_guide, "captured", lambda *_: pytest.fail("legacy capture"))
    root, calls = built(session, monkeypatch)
    move(session, root, .2)
    row = session.command("guide.inspect")["checkpoints"][0]
    assert row["route"] == "RigidRBF" and len(calls) == 1
