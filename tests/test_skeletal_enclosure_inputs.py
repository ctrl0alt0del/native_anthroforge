import json
from types import SimpleNamespace

import numpy as np
import pytest

from anthroforge.application import skeletal_volumes
from anthroforge.application.preferences import PreferenceStore
from anthroforge.avbd_runtime import coincident_sources, guide_ancestry
from tests.graph_fixtures import add_graph, mesh_scp


def root(session):
    return session.command("guide.inspect")["checkpoints"][0]


def test_preferences_control_sheet_thickness_across_rebuilds(session, tmp_path, dense_box_guide):
    sheet = tmp_path / "sheet.obj"
    sheet.write_text("v -0.5 -0.5 0\nv 0.5 -0.5 0\nv 0.5 0.5 0\nv -0.5 0.5 0\nf 1 2 3 4\n")
    owner = mesh_scp(session, sheet)
    authored = session.document.entity(owner).result.asset
    session.command("guide.checkpoint.build", checkpoint=root(session)["id"])
    session.wait()
    before = session.assets[root(session)["asset"]].mesh.bounds
    session.command("preferences.set", scp_minimum_thickness=0.08)
    session.command("guide.checkpoint.build", checkpoint=root(session)["id"])
    session.wait()
    after = session.assets[root(session)["asset"]].mesh.bounds
    assert after[5] - after[2] > before[5] - before[2] + 0.04
    assert session.document.entity(owner).result.asset == authored
    assert root(session)["current"] and not session.scheduler.errors


@pytest.mark.parametrize("bad", [0, -0.1, float("inf"), float("nan"), True])
def test_invalid_thickness_preserves_saved_preference(tmp_path, bad):
    store = PreferenceStore(tmp_path / "prefs.json")
    store.update(scp_minimum_thickness=0.025)
    with pytest.raises(ValueError, match="finite positive"):
        store.update(scp_minimum_thickness=bad)
    assert PreferenceStore(store.path).value.scp_minimum_thickness == 0.025


def test_reused_geometry_keeps_both_authored_contributors(session):
    root_scp = session.command("scp.empty", name="Assembly")
    first, second = (add_graph(session, parent=root_scp) for _ in range(2))
    session.wait()
    stage = session.document.guiding_surface.layers[-1].stage
    data = session.resources.skin[stage.data]
    stages = json.loads(data.metadata)["construction"]["enclosures"]
    assert [r["entity"] for r in stages] == [first, second]
    assert stages[1]["execution"] == "coincident" and stages[1]["frames"] == 0
    assert np.all(data.arrays["face_contributors"] == 3)
    assert {r.source for r in session.document.guiding_surface.checkpoints} == {first, second}


def test_partial_overlap_is_a_distinct_obstacle():
    points = np.eye(3)
    mesh = points, np.array([[0, 1, 2]])
    moved = points + [0.001, 0, 0], mesh[1]
    run = SimpleNamespace(steps=[SimpleNamespace(route="follow")] * 3, meshes=[mesh, mesh, moved])
    assert coincident_sources.aliases(run) == {1: 0}


def test_alias_across_64_sources_keeps_only_matching_faces(tmp_path):
    before, after = tmp_path / "a", tmp_path / "b"
    before.mkdir()
    after.mkdir()
    np.save(before / guide_ancestry.FILE, np.array([[2], [5]], dtype="<u8"))
    coincident_sources.extend_owners(before, after, 2, 64)
    assert np.load(after / guide_ancestry.FILE).tolist() == [[2, 0], [5, 1]]


def test_closed_thin_slab_only_expands_to_configured_width():
    points = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-0.001, 0.001)])
    faces = np.array([[0, 1, 2]])
    after = skeletal_volumes.closed_points(points, faces, 0.02)
    np.testing.assert_allclose(after[:, :2], points[:, :2])
    assert np.ptp(after[:, 2]) == pytest.approx(0.02)
    assert skeletal_volumes.closed_points(points, faces, 0.001) is points
