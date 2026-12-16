"""User-supplied geometry through ordinary checkpoint and Membrane commands."""

from dataclasses import replace

import igl
import numpy as np
import pytest
from scipy.spatial import ConvexHull

from anthroforge.application import guide_paint, storage
from anthroforge.application.mesh_fit import corrections, footprint, intake, placement, review
from anthroforge.application.mesh_fit.model import Draft, Mark, Surface, Target
from tests.test_direct_membrane import guide


def grid():
    xy = np.mgrid[-30:31, -30:31].reshape(2, -1).T
    v = np.column_stack((xy * .001, np.zeros(len(xy))))
    i = np.arange(len(xy)).reshape(61, 61)[:-1, :-1].ravel()
    f = np.vstack([i[:, None] + [0, 61, 62], i[:, None] + [0, 62, 1]])
    return Surface(v, f.astype(np.int64))


def test_multiple_regions_and_opening():
    patch = grid()
    x, y, _ = patch.v.T * 1000
    d = np.hypot(x + 12, y)
    mask = ((d < 14) & (d > 5)) | (np.hypot(x - 16, y) < 8)
    draft = Draft("test", "test", Target("test", "", 0), None)
    regions = list(footprint.split(placement.Guide(patch), patch, mask, draft))
    assert sorted(len(r.rows) for r in regions) == [1, 2]
    assert all(len(row) >= 3 for region in regions for row in region.rows)


def test_gap_obstruction_and_marks():
    lower = grid()
    upper = lower.v + [0, 0, .003]
    faces = np.vstack([lower.f, lower.f[:, ::-1] + len(upper)])
    guide = placement.Guide(Surface(np.vstack([lower.v, upper]), faces))
    with pytest.raises(ValueError, match="fold|crosses"):
        guide.solve([[0, 0, 0]], np.array([.002]))
    np.testing.assert_allclose(guide.solve([[0, 0, 0]], np.array([.001])), [[0, 0, .001]])
    with pytest.raises(ValueError, match="conflict"):
        marks = [Mark(kind, (0, 0, 0), .003) for kind in ("keep", "remove")]
        corrections.apply(guide, lower, lower, marks, None, None, .09)


@pytest.mark.parametrize("suffix", [".obj", ".ply", ".stl"])
def test_file_units_and_cleanup(session, tmp_path, suffix):
    mesh = grid()
    path = tmp_path / ("sheet" + suffix)
    igl.write_triangle_mesh(str(path), mesh.v * 1000, mesh.f)
    src = intake.intake(session.engine, path, .001, True)
    assert src.counts == (len(mesh.f),)
    np.testing.assert_allclose(np.ptp(src.full.v, axis=0), [.06, 0, .06], atol=1e-7)
    assert not src.full.v.flags.writeable
    with pytest.raises(ValueError, match="Allow repair"):
        intake.component(session.engine, src, 0, False)


def prepared(session, x):
    loop = [[x + a, b, .5] for a, b in ((-.08, -.1), (.08, -.1), (.08, .1), (-.08, .1))]
    point = [x, 0, .5]
    region = footprint.Region((loop,), point, frozenset(), 320, ())
    p = guide_paint.prepare(session.document, session.resources, [loop], point, 0)
    return review.Candidate(region, p)


@pytest.fixture
def imported(session, tmp_path):
    guide(session)
    path = tmp_path / "sheet.obj"
    patch = grid()
    igl.write_triangle_mesh(str(path), patch.v, patch.f)
    session.command("mesh_import.open", path=str(path), units=1)
    session.wait()
    path.unlink()
    draft, = session.mesh_fit.drafts
    assert "Allow repair" in draft.review
    return draft


def test_transient(session, imported, tmp_path):
    key = session.command("mesh_fit.edit", mesh=imported.id, action="duplicate")
    clone = session.mesh_fit.get(key)
    assert clone.source is imported.source
    session.command("mesh_fit.edit", mesh=key, action="visible", value=False)
    assert imported.visible and not session.mesh_fit.get(key).visible
    path = tmp_path / "draft.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    doc, _ = storage.read_package(path, session.engine)
    assert not doc.objects and key not in doc.registry.records
    session.command("undo")
    assert session.mesh_fit.get(key) is clone


def staged(session, draft):
    values = tuple(prepared(session, x) for x in [-.2, .2])
    changed = replace(draft, result=values, selected=(0, 1), review="")
    session.begin()
    session.mesh_fit.replace(draft, changed)
    session.commit()
    return changed


def test_failed_reset_guards_the_old_outline_until_reverted(session, imported):
    draft = staged(session, imported)
    session.command("mesh_import.prepare", mesh=draft.id, parts=[])
    session.wait()
    status = session.command("mesh_fit.status")
    assert status["state"] == "failed" and status["owner"] == draft.id
    assert status["meshes"][0]["source_pending"]
    with pytest.raises(ValueError, match="revert"):
        session.command("mesh_footprint.approve", mesh=draft.id)
    assert session.mesh_fit.get(draft.id) is draft
    session.command("mesh_import.choose", mesh=draft.id, parts=list(draft.parts))
    assert len(session.command("mesh_footprint.approve", mesh=draft.id)) == 2


def test_pending_options_are_separate_from_the_prepared_mesh(session, imported):
    draft = staged(session, imported)
    copy = session.command("mesh_fit.edit", mesh=draft.id, action="duplicate")
    session.command("mesh_import.choose", mesh=copy, parts=[0], repair=True)
    original, second = session.command("mesh_fit.status")["meshes"]
    assert not original["source_pending"] and not original["repair"]
    assert second["source_pending"] and second["repair"] and not second["applied_repair"]
    with pytest.raises(ValueError, match="revert"):
        session.command("mesh_footprint.approve", mesh=copy)
    assert len(session.command("mesh_footprint.approve", mesh=draft.id)) == 2


def test_backside_controls_and_marks_are_occluded():
    from anthroforge.desktop.mesh_fit_scene import visible_points

    guide = placement.Guide(grid())
    ray = dict(origin=[.0002, .0003, .1], direction=[0, 0, -1])
    samples = [[.0002, .0003, z] for z in [.003, 0, -.002, .2]]
    assert visible_points(guide, samples, [ray] * 4) == [True, True, False, False]


def test_only_parent_checkpoint_gets_render_offset(session, imported):
    from anthroforge.desktop.skin_scene import supports_membrane

    draft = staged(session, imported)
    assert not supports_membrane(session.document, draft.target.asset)
    session.command("mesh_footprint.approve", mesh=draft.id)
    assert supports_membrane(session.document, draft.target.asset)
    assert not supports_membrane(session.document, "another checkpoint")
    session.command("undo")
    assert not supports_membrane(session.document, draft.target.asset)


def test_atomic_approval(session, imported):
    draft = staged(session, imported)
    before = session.history.cursor
    keys = session.command("mesh_footprint.approve", mesh=draft.id)
    assert len(keys) == 2 and session.history.cursor == before + 1
    assert not session.mesh_fit.drafts
    assert all(not session.document.object(k).inputs for k in keys)
    session.command("undo")
    assert session.mesh_fit.get(draft.id) is draft and not session.document.objects
    session.command("redo")
    assert not session.mesh_fit.drafts and len(session.document.objects) == 2


def test_rollback(session, imported, monkeypatch):
    draft = staged(session, imported)
    original = guide_paint.install

    def broken(*args):
        if session.document.objects:
            raise ValueError("second region failed")
        return original(*args)

    monkeypatch.setattr(guide_paint, "install", broken)
    with pytest.raises(ValueError, match="second region"):
        session.command("mesh_footprint.approve", mesh=draft.id)
    assert not session.document.objects and session.mesh_fit.get(draft.id) is draft


def test_stale_and_unselected_regions(session, imported):
    draft = staged(session, imported)
    duplicate = replace(draft, result=(draft.result[0],) * 2)
    with pytest.raises(ValueError, match="Overlapping"):
        review.approved(session, duplicate)
    stale = replace(draft.target, revision=draft.target.revision + 1)
    with pytest.raises(ValueError, match="checkpoint changed"):
        review.approved(session, replace(draft, target=stale))
    with pytest.raises(ValueError, match="select a valid region"):
        review.approved(session, review.select(draft, []))
    session.command("mesh_fit.edit", mesh=draft.id, action="regions", indices=[1])
    key, = session.command("mesh_footprint.approve", mesh=draft.id)
    assert session.document.object(key).loops == draft.result[1].preview.surface.loops


def test_cancel_import_without_publication(session, tmp_path):
    guide(session)
    path = tmp_path / "sheet.obj"
    patch = grid()
    igl.write_triangle_mesh(str(path), patch.v, patch.f)
    before = session.history.cursor
    session.command("mesh_import.open", path=str(path), units=1)
    session.command("mesh_fit.cancel")
    session.wait()
    assert session.history.cursor == before
    assert not session.mesh_fit.drafts


def test_view_projection_is_local():
    patch = grid()
    mesh = Surface(patch.v + [0, 0, .002], patch.f)
    marks = [Mark("project", (0, 0, 0), .01, (0, 0, 1))]
    scores = np.zeros(len(patch.v))
    gaps = np.full(len(patch.v), .002)
    corrections.apply(placement.Guide(patch), patch, mesh, marks, scores, gaps, .09)
    assert scores.max() == 1
    assert not scores[np.linalg.norm(patch.v, axis=1) > .011].any()


def test_repair_separates_touching_shells_without_losing_faces(session, tmp_path):
    v = np.array([[0., 0., 0.], [1, 0, 0], [0, 1, 0], [0, 0, 1], [0, -1, 0], [0, 0, -1]])
    tetra = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]], np.int64)
    f = np.vstack((tetra, np.array([0, 1, 4, 5])[tetra]))
    path = tmp_path / "touching.obj"
    igl.write_triangle_mesh(str(path), v, f)
    src = intake.intake(session.engine, path, 1, False)
    assert src.counts == (8,)
    repaired = intake.separate(session.engine, src, (0,))
    assert repaired.counts == (4, 4)
    np.testing.assert_array_equal(src.full.v[src.full.f], repaired.full.v[repaired.full.f])


def write_pair(path):
    indices = np.arange(5000)
    z = 1 - (2 * indices + 1) / len(indices)
    radius = np.sqrt(1 - z * z)
    angle = indices * np.pi * (3 - np.sqrt(5.))
    sphere = np.stack((radius * np.cos(angle), radius * np.sin(angle), z), 1)
    points = sphere * [.057, .172, .023]
    faces = ConvexHull(points).simplices.astype(np.int64)
    vertices = np.vstack((points + [-.20, 0, .525], points + [.20, 0, .525]))
    igl.write_triangle_mesh(str(path), vertices, np.vstack((faces, faces + len(points))))


def finish(session, operation, **args):
    session.command(operation, **args)
    session.wait()
    status = session.command("mesh_fit.status")
    assert not status["error"], status
    return session.mesh_fit.drafts[0]


def import_pair(session, path):
    guide(session, 2302)
    write_pair(path)
    draft = finish(session, "mesh_import.open", path=str(path), units=1)
    path.unlink()
    finish(session, "mesh_import.prepare", mesh=draft.id, parts=[0, 1])
    session.command("mesh_fit.edit", mesh=draft.id, action="dock")
    ready = finish(session, "mesh_footprint.preview", mesh=draft.id)
    assert ready.selected == (0, 1)
    return ready


def test_recover_rebuilt_checkpoint_and_approve(session, tmp_path):
    draft = import_pair(session, tmp_path / "pair.obj")
    finish(session, "skin.configure", section="draft_settings", values=dict(root_vertices=2360))
    if any(r.stage.asset == draft.target.asset for r in session.document.guiding_surface.layers):
        finish(session, "guide.checkpoint.build", checkpoint=draft.target.checkpoint)
    with pytest.raises(ValueError, match="checkpoint changed"):
        session.command("mesh_footprint.approve", mesh=draft.id)
    renewed = finish(session, "mesh_fit.recover", mesh=draft.id)
    assert not renewed.result and renewed.pose.docked is not None
    assert all(p.layer == renewed.target.checkpoint for p in renewed.contacts)
    finish(session, "mesh_footprint.preview", mesh=draft.id)
    keys = session.command("mesh_footprint.approve", mesh=draft.id)
    assert len(keys) == 2
    assert all(session.document.object(k).support_layer == renewed.target.checkpoint for k in keys)
