from anthroforge.application import storage
from anthroforge.application.session import Session
from anthroforge.core import guide_support
from tests.graph_fixtures import add_graph
from tests.test_guide_layer_lifecycle import model


def prepare(session, file, selected, **options):
    inspection = session.command("assembly.inspect", path=str(file))
    session.wait()
    request = session.command("assembly.prepare", source=inspection["source"], selected=[selected], **options)
    session.wait()
    status = session.command("assembly.status")
    assert status.get("ready"), status
    return request["token"], status


def source_file(session, tmp_path):
    source = Session("Layered source", preferences=session.preferences)
    try:
        lower, upper, _ = model(source)
        path = tmp_path / "source.anthroforge"
        storage.atomic_save(path, source.document, source.resources)
        return path, lower, upper
    finally:
        source.close()


def test_import_with_lower_anatomy_names_dependencies_before_commit(session, tmp_path):
    path, lower, upper = source_file(session, tmp_path)
    token, status = prepare(session, path, upper, guide_strategy="include_supports", guide_settings="apply_source")
    assert {lower, upper} <= status["selection"].keys()
    imported = session.command("assembly.import", token=token)["identities"]
    session.wait()
    doc = session.document
    assert guide_support.support(doc, doc.object(imported[upper])) == doc.guiding_surface.layers[1].id
    rows = session.command("guide.inspect")["checkpoints"]
    assert all(r["current"] for r in rows), (rows, [(j.kind, j.error) for j in session.scheduler.jobs if j.error])


def test_explicit_mapping_previews_world_positions_and_omits_lower_muscle(session, tmp_path):
    path, lower, upper = source_file(session, tmp_path)
    add_graph(session, "box")
    session.wait()
    token, status = prepare(session, path, upper, guide_strategy="map", destination_layer="root")
    assert lower not in status["selection"]
    assert any(r.get("after") and r.get("before") for r in status["evidence"])
    imported = session.command("assembly.import", token=token)["identities"]
    session.wait()
    doc = session.document
    assert guide_support.support(doc, doc.object(imported[upper])) == "root"
    rows = session.command("guide.inspect")["checkpoints"]
    assert all(r["current"] for r in rows), (rows, [(j.kind, j.error) for j in session.scheduler.jobs if j.error])
