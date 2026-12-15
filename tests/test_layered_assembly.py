import pytest

from anthroforge.application import storage
from anthroforge.application.session import Session
from anthroforge.core import guide_support
from tests.graph_fixtures import add_graph
from tests.test_guide_layer_lifecycle import model

pytestmark = pytest.mark.usefixtures("dense_box_guide")


def prepare(session, file, selected, **options):
    inspection = session.command("assembly.inspect", path=str(file))
    session.wait()
    if options.get("guide_strategy") == "include_supports":
        rows = session.command("assembly.status")["guide_layers"]
        options["guide_layer_map"] = {r["id"]: session.document.guiding_surface.active
            for r in rows}
    request = session.command("assembly.prepare", source=inspection["source"], selected=[selected], **options)
    session.wait()
    status = session.command("assembly.status")
    assert status.get("ready"), status
    return request["token"], status


def source_file(session, tmp_path):
    source = Session("Layered source", preferences=session.preferences)
    try:
        source.command("skin.configure", section="draft_settings", values=dict(root_vertices=802))
        lower, upper, _ = model(source)
        path = tmp_path / "source.anthroforgex"
        storage.atomic_save(path, source.document, source.resources)
        return path, lower, upper
    finally:
        source.close()


def test_import_with_lower_anatomy_names_dependencies_before_commit(session, tmp_path):
    path, lower, upper = source_file(session, tmp_path)
    add_graph(session, "box")
    dest = session.document.guiding_surface.active
    token, status = prepare(session, path, upper, guide_strategy="include_supports", guide_settings="apply_source")
    assert {lower, upper} <= status["selection"].keys()
    imported = session.command("assembly.import", token=token)["identities"]
    session.wait()
    doc = session.document
    assert all(guide_support.support(doc, doc.object(imported[k])) == dest for k in (lower, upper))
    rows = session.command("guide.inspect")["checkpoints"]
    assert all(r["current"] for r in rows), (rows, [(j.kind, j.error) for j in session.scheduler.jobs if j.error])


def test_explicit_mapping_previews_world_positions_and_omits_lower_muscle(session, tmp_path):
    path, lower, upper = source_file(session, tmp_path)
    add_graph(session, "box")
    session.wait()
    dest = session.document.guiding_surface.active
    token, status = prepare(session, path, upper, guide_strategy="map", destination_layer=dest)
    assert lower not in status["selection"]
    assert any(r.get("after") and r.get("before") for r in status["evidence"])
    imported = session.command("assembly.import", token=token)["identities"]
    session.wait()
    doc = session.document
    assert guide_support.support(doc, doc.object(imported[upper])) == dest
    rows = session.command("guide.inspect")["checkpoints"]
    assert all(r["current"] for r in rows), (rows, [(j.kind, j.error) for j in session.scheduler.jobs if j.error])
