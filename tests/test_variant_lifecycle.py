import pytest

from tests.test_variant_review import apply, review
from tests.test_variants import variant


def test_root_undo_releases_runtime_context_and_redo_restores_saved_edits(session, assembly):
    key = variant(session, assembly[1])
    session.command("scp.rename", entity=assembly[1], name="Variant edit")
    session.command("variant.leave")
    session.command("undo")
    session.wait()
    assert key not in session.contexts.states
    session.command("redo")
    session.command("variant.enter", variant=key)
    assert session.document.entity(assembly[1]).name == "Variant edit"


def test_removal_protects_checkpoint_links_and_is_undoable(session, assembly):
    key = variant(session, assembly[1])
    checkpoint = session.command("variant.checkpoint")["id"]
    with pytest.raises(ValueError, match="dependent"):
        session.command("variant.remove", variant=key)
    session.command("variant.remove", variant=checkpoint)
    session.command("variant.remove", variant=key)
    session.wait()
    assert key not in session.contexts.states
    session.command("undo")
    session.command("variant.enter", variant=key)
    assert session.contexts.visible == key


def test_support_status_changes_and_refresh_does_not_change_accepted(session):
    from tests.test_tissue_workflow import assembly

    bone, _, tissue = assembly(session)
    key = variant(session, tissue)
    session.command("variant.leave")
    session.command("scp.transform", entity=bone, values=[0, 0, 0.2, 0, 0, 0, 1, 1, 1])
    session.wait()
    before = session.document
    assert session.command("variant.inspect")["variants"][0]["outdated"]
    apply(session, review(session, key, mode="refresh"))
    assert session.document.entities == before.entities
    assert not session.command("variant.inspect")["variants"][0]["outdated"]
