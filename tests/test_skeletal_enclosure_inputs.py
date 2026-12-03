import json
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from anthroforge.application import skeletal_volumes
from anthroforge.application.preferences import PreferenceStore
from anthroforge.avbd_runtime import coincident_sources, guide_ancestry
from anthroforge.desktop import skin_scene
from tests.test_shared_curves import assembly
from tests.test_shrinkwrap import wrapped_pair


def root(session):
    return session.command("guide.inspect")["layers"][0]


def test_collapsed_edit_keeps_visible_guide_and_recovers(session):
    target, owner, _ = wrapped_pair(session)
    before = root(session)
    assert before["current"]
    session.command("scp.transform", entity=target, values=[1, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait()
    waiting = root(session)
    assert waiting["state"] == "waiting" and not waiting["current"]
    assert session.document.entity(owner).name in waiting["reason"]
    assert skin_scene.displayed(session).asset == waiting["asset"] == before["asset"]
    with pytest.raises(ValueError, match="form a surface"):
        session.command("guide.layer.build", layer="root")
    session.command("scp.transform", entity=target, values=[0, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait()
    assert root(session)["current"] and not session.scheduler.errors


def test_open_project_with_collapsed_first_input_waits_without_partial_guide(session, tmp_path):
    from anthroforge.application import storage
    from anthroforge.core.guiding_surface import GuidingSurface

    target, owner, _ = wrapped_pair(session)
    session.command("scp.transform", entity=target, values=[1, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait()
    document = replace(session.document, guiding_surface=GuidingSurface())
    path = tmp_path / "before-first-guide.anthroforge"
    storage.atomic_save(path, document, session.resources)
    session.command("open", path=str(path))
    session.wait()
    assert root(session)["state"] == "waiting" and not root(session)["asset"]
    assert document.entity(owner).name in root(session)["reason"]
    assert skin_scene.displayed(session) is None and not session.scheduler.errors


def test_preferences_control_sheet_thickness_across_rebuilds(session):
    owner = session.command("primitive.create", kind="LOFT")
    session.wait()
    authored = session.document.entity(owner).result.asset
    before = session.assets[root(session)["asset"]].mesh.bounds
    session.command("preferences.set", scp_minimum_thickness=0.08)
    session.command("guide.layer.build", layer="root")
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
    _, _, first, second = assembly(session)
    stage = session.document.guiding_surface.layers[0].stage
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
