"""Catalogue regions on a guide layer (spec 8, Q49); SCP regions: test_graph_replacement."""

from tests.test_guide_bindings import coarse
from tests.test_skin_jobs import build, imported, mock_builder


def region_inspection(session, region):
    return session.command("catalogue.region.inspect", region=region)


def test_guide_layer_region_is_lineaged_and_needs_redefining_after_a_remesh(session, monkeypatch):
    imported(session, monkeypatch)
    build(session)
    region = session.command(
        "catalogue.region.set", target="root", role="GUIDE_LAYER", name="Patch", triangles=[0, 1]
    )
    row = region_inspection(session, region)
    assert row["available"] and (row["role"], row["construction"]) == ("GUIDE_LAYER",) * 2
    mock_builder(monkeypatch, coarse)
    session.command("guide.checkpoint.build",
        checkpoint=session.document.guiding_surface.layers[0].id)
    session.wait()
    row = region_inspection(session, region)
    assert not row["available"] and "redefine" in row["reason"]
