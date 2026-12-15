"""Inspection cutaways share section jobs and cannot change the authored project."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import guide_contributions
from anthroforge.application.tissue_crop_view import world_plane
from anthroforge.core.tissue_settings import TissueCrop
from tests.legacy_material_crop import install
from tests.test_guide_layer_lifecycle import point_tissue
from tests.test_tissue_workflow import assembly, roundtrip

pytestmark = pytest.mark.usefixtures("dense_box_guide")


def crop(session, target, **changes):
    session.command("tissue.crop", target=target, changes=changes)
    session.wait()
    return session.command("tissue.inspect.status", kind="section")


@pytest.mark.parametrize("envelope", [False, True])
def test_crop_only_runs_inspection_and_keeps_guide_current(session, envelope):
    _, _, target = assembly(session)
    session.command("tissue.configure", target=target, changes=dict(both_sides=envelope))
    session.wait()
    before, history = session.document, session.history.cursor
    start = len(session.scheduler.jobs)
    assert crop(session, target, enabled=True)["report"]["surfaces"][0]["lines"]
    outside = crop(session, target, origin=[100, 0, 0])
    assert outside["state"] == "ready" and not outside["report"]["surfaces"][0]["lines"]
    assert crop(session, target, enabled=False)["state"] == "idle"
    assert session.document is before and session.history.cursor == history
    jobs = session.scheduler.jobs[start:]
    assert all(job.kind == "tissue_inspection" and not job.writes for job in jobs)
    assert all(row["state"] == "current" for row in session.command("guide.inspect")["checkpoints"])


def test_crop_is_transient_and_roundtrip_keeps_anatomy(session, tmp_path):
    _, _, target = assembly(session)
    item = session.document.object(target)
    crop(session, target, enabled=True, origin=[100, 0, 0])
    roundtrip(session, tmp_path / "inspection.anthroforgex")
    assert session.tissue_inspection.crop is None
    assert session.document.object(target) == item
    assert all(row["state"] == "current" for row in session.command("guide.inspect")["checkpoints"])


def test_invalid_plane_leaves_previous_view_usable(session):
    _, _, target = assembly(session)
    crop(session, target, enabled=True)
    before = session.tissue_inspection.crop
    with pytest.raises(ValueError, match="nonzero"):
        crop(session, target, normal=[0, 0, 0])
    assert session.tissue_inspection.crop is before
    assert crop(session, target, positive=False)["report"]["plane"] == [-1, 0, 0, 0]


def test_crop_plane_follows_tissue_frame_under_reflection_and_scale():
    frame = np.array([[0,-2,0,3],[-3,0,0,4],[0,0,0.5,5],[0,0,0,1]])
    settings = TissueCrop(True, (1,2,3), (1,-1,2), False)
    plane = np.asarray(world_plane(settings, frame))
    on_plane = np.array([*settings.origin, 1])
    retained = on_plane - [*settings.normal, 0]
    assert np.linalg.norm(plane[:3]) == pytest.approx(1)
    assert plane @ frame @ on_plane == pytest.approx(0, abs=1e-12)
    assert plane @ frame @ retained > 0


@pytest.mark.parametrize("sibling", [False, True])
def test_legacy_empty_cut_keeps_other_contributions(session, sibling):
    _, _, target = assembly(session)
    if sibling:
        point_tissue(session, "Retained muscle", session.document.guiding_surface.active, 0.3)
    install(session, target, enabled=True, origin=(100, 0, 0))
    guide = session.document.guiding_surface
    assert all(row["state"] == "current" for row in session.command("guide.inspect")["checkpoints"])
    vertices = session.assets[guide.layers[1].stage.asset].mesh.array(0).copy()
    root = session.assets[guide.layers[0].stage.asset].mesh.array(0)
    assert (np.max(np.abs(vertices - root)) > 0) == sibling
    session.command("object.delete", target=target)
    session.wait()
    rows = session.document.guiding_surface.layers
    assert len(rows) == 1 + int(sibling)
    np.testing.assert_array_equal(vertices, session.assets[rows[-1].stage.asset].mesh.array(0))


def test_legacy_empty_stage_reports_no_samples_but_failed_geometry_stays_invalid(session):
    _, _, target = assembly(session)
    install(session, target, enabled=True, origin=(100, 0, 0))
    for stage, reference in (("intrinsic", "rest"), ("rest", "intrinsic"), ("final", "intrinsic")):
        session.command("tissue.inspect.compare", target=target, stage=stage, reference=reference)
        session.wait()
        status = session.command("tissue.inspect.status", kind="comparison")
        assert "No surface remains" in status["error"] and not status["report"]
    item = session.document.object(target)
    failed = replace(item, final_result=replace(item.final_result, status="failed"))
    assert not guide_contributions.empty_material_cut(failed, session.resources)
