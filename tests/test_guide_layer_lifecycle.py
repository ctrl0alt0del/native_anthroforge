from pathlib import Path

from anthroforge.application import storage
from anthroforge.core.guide_support import support
from tests.graph_fixtures import add_graph

CUBE = Path(__file__).resolve().parents[1] / "examples/primitives/cube.obj"


def point_tissue(session, name, layer, x):
    point = session.command("construction.point.create", guided=True, layer=layer, position=[x, .1, 2 if x < 0 else -2])
    anchor = session.command("anchor.create", source=point)["object_id"]
    key = session.command("tissue.create", name=name, source=anchor, layer=layer, preset="CLOSED_BULK")
    session.wait()
    assert all(row["current"] for row in session.command("guide.inspect")["layers"]), [(j.kind, j.error) for j in session.scheduler.jobs if j.error]
    return key


def model(session):
    add_graph(session, "box")
    session.wait()
    low = point_tissue(session, "lower", "root", -.25)
    layer = session.document.guiding_surface.layers[-1].id
    high = point_tissue(session, "upper", layer, .3)
    return low, high, layer


def test_move_wait_place_commit_undo_and_saved_source(session, tmp_path):
    low, high, dest = model(session)
    session.command("guide.move.begin", target=low, layer=dest)
    session.wait()
    assert session.command("guide.move.status")["phase"] == "awaiting_place"
    saved = tmp_path / "preplace.anthroforge"
    session.command("save", path=str(saved), blocked_policy="wait")
    session.wait()
    doc, _ = storage.read_package(saved, session.engine)
    assert support(doc, doc.object(low)) == "root"
    confirm(session, low, dest)
    session.command("undo")
    session.wait()
    assert support(session.document, session.document.object(low)) == "root"


def confirm(session, low, dest):
    session.command("guide.move.place")
    session.wait()
    state = session.command("guide.move.status")
    assert state["phase"] == "review", state
    session.command("guide.move.commit")
    session.wait()
    assert support(session.document, session.document.object(low)) == dest


def test_delete_pass_through_rebinds_material_and_preserves_survivor(session):
    low, high, layer = model(session)
    terminal = session.document.guiding_surface.layers[-1].id
    session.command("object.delete", target=low)
    session.wait()
    review = session.command("guide.layer.deletion", layer=layer)
    assert session.document.object(high).source in review["constructions"]
    session.command("guide.layer.delete", layer=layer, rebind=True)
    session.wait()
    assert [row.id for row in session.document.guiding_surface.layers] == ["root", terminal]
    assert support(session.document, session.document.object(high)) == "root"


def test_move_cancel_keeps_committed_project_and_fresh_lower_layer(session):
    low, _, dest = model(session)
    before = session.document.guiding_surface
    session.command("guide.move.begin", target=low, layer=dest)
    session.wait()
    session.command("guide.move.cancel")
    assert session.document.guiding_surface == before
    assert support(session.document, session.document.object(low)) == "root"
