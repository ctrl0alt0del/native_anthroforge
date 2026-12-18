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
    assert len(calls) == 1


def test_unknown_mode_has_no_side_effect(session):
    doc = session.document
    with pytest.raises(ValueError):
        session.command("guide.reconciliation.set", mode="unknown")
    assert doc == session.document
