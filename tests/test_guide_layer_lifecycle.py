import pytest

from anthroforge.application import storage
from anthroforge.core.guide_support import support
from tests.graph_fixtures import add_graph
from tests.test_skin_jobs import mock_builder


@pytest.fixture(autouse=True)
def bounded_builder(monkeypatch):
    mock_builder(monkeypatch)


def point_tissue(session, name, layer, x):
    point = session.command("construction.point.create", guided=True, layer=layer, position=[x, .1, 2 if x < 0 else -2])
    anchor = session.command("anchor.create", source=point)["object_id"]
    key = session.command("tissue.create", name=name, source=anchor, layer=layer, preset="CLOSED_BULK")
    session.wait()
    errors = [(j.kind, j.error) for j in session.scheduler.jobs if j.error]
    assert all(row["current"] for row in session.command("guide.inspect")["checkpoints"]), errors
    return key


def model(session):
    add_graph(session, "box")
    session.wait()
    low = point_tissue(session, "lower", session.document.guiding_surface.active, -.25)
    layer = session.document.guiding_surface.layers[-1].id
    high = point_tissue(session, "upper", layer, .3)
    return low, high, layer


def test_move_wait_place_commit_undo_and_saved_source(session, tmp_path):
    _, high, original = model(session)
    session.command("guide.move.begin", target=high, checkpoint="root")
    session.wait()
    assert session.command("guide.move.status")["phase"] == "awaiting_place"
    saved = tmp_path / "preplace.anthroforgex"
    session.command("save", path=str(saved), blocked_policy="wait")
    session.wait()
    doc, _ = storage.read_package(saved, session.engine)
    assert support(doc, doc.object(high)) == original
    confirm(session, high, "root")
    session.command("undo")
    session.wait()
    assert support(session.document, session.document.object(high)) == original


def confirm(session, low, dest):
    session.command("guide.move.place")
    session.wait()
    state = session.command("guide.move.status")
    assert state["phase"] == "review", state
    session.command("guide.move.commit")
    session.wait()
    assert support(session.document, session.document.object(low)) == dest
    assert not session.document.guiding_surface.orphans


def test_last_member_removal_detaches_dependents_and_undo_recovers_them(session):
    low, high, layer = model(session)
    session.command("guide.checkpoint.select", checkpoint=layer)
    original = session.document.guiding_surface
    session.command("object.delete", target=low)
    session.wait()
    updated = session.document.guiding_surface
    assert not updated.active and len(updated.layers) == 1
    assert high in updated.orphans[0].objects
    assert updated.orphans[0].positions
    session.command("undo")
    session.wait()
    assert session.document.guiding_surface == original


def test_move_cancel_keeps_committed_project_and_fresh_lower_layer(session):
    _, high, original = model(session)
    before = session.document.guiding_surface
    session.command("guide.move.begin", target=high, checkpoint="root")
    session.wait()
    session.command("guide.move.cancel")
    assert session.document.guiding_surface == before
    assert support(session.document, session.document.object(high)) == original


def test_move_to_disappearing_output_is_refused_before_preview(session):
    low, _, dest = model(session)
    before = session.document.guiding_surface
    with pytest.raises(ValueError, match="disappears"):
        session.command("guide.move.begin", target=low, checkpoint=dest)
    assert session.command("guide.move.status")["phase"] == "idle"
    assert session.document.guiding_surface == before
