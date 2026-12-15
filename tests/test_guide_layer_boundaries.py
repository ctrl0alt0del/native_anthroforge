from dataclasses import replace

import pytest

from anthroforge.application import vcp_format
from anthroforge.core.guide_support import identity
from tests.graph_fixtures import add_graph
from tests.test_guide_layer_lifecycle import model, point_tissue
from tests.test_skin_jobs import mock_builder


@pytest.fixture(autouse=True)
def bounded_guide(monkeypatch):
    mock_builder(monkeypatch)


def test_old_guided_muscle_in_retained_snapshot_reports_name_and_scope():
    record = dict(kind="guided_vcp_1", state=dict(name="Oblique", id="old"))
    scene = dict(reconstruction=dict(snapshots=[dict(id="checkpoint", scene=dict(objects=[record]))]))
    with pytest.raises(ValueError, match="main/snapshot/checkpoint: Oblique"):
        vcp_format.require(scene)


def test_curve_rejects_mixed_support_even_if_two_meshes_coincide(session):
    _, _, layer = model(session)
    points = [dict(position=[-.2, .2, 2]), dict(position=[.2, .25, 2])]
    key = session.command("curve.create", engine="GEODESIC", layer="root", points=points)
    curve = session.document.object(key)
    a, b = curve.points
    changed = replace(b, guide=replace(b.guide, layer=layer))
    with pytest.raises(ValueError, match="different guide layers"):
        identity(replace(curve, points=(a, changed)))


def test_upper_penetration_blocks_publication_while_root_remains_current(session):
    add_graph(session, "box")
    session.wait()
    point_tissue(session, "lower", "root", -.25)
    root, lower = session.document.guiding_surface.layers
    point = session.command("construction.point.create", guided=True, layer=lower.id,
        position=[-.25, .1, 2])
    anchor = session.command("anchor.create", source=point)["object_id"]
    session.command("tissue.create", source=anchor, name="upper", preset="CLOSED_BULK", layer=lower.id)
    session.wait()
    states = session.command("guide.inspect")["checkpoints"]
    assert states[0]["current"] and states[1]["current"]
    assert session.document.guiding_surface.layers[:2] == (root, lower)
    assert states[2]["state"] == "failed" and "penetration" in states[2]["reason"]
