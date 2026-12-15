"""Construct actual geodesic Membranes on a controlled native guide."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application.guide_projection import project
from anthroforge.application.muscle_paint import brush, fit, lifetime
from anthroforge.application.muscle_paint.model import Draft, Options
from anthroforge.application.muscle_paint.service import inputs
from anthroforge.native.mesh import NativeCancellation
from tests.test_skin_jobs import build, imported


@pytest.fixture
def guide(session, monkeypatch):
    imported(session, monkeypatch)
    stage = build(session)
    mesh = session.assets[stage.asset].mesh
    return session, mesh


def test_private_fit(guide):
    session, mesh = guide
    layers = session.document.guiding_surface
    draft = Draft("Pectoral", layers.active, layers.drawing.stage.asset)
    points = [(-0.3, 0, 0.51), (0.3, 0, 0.51)]
    strokes, support = brush.gesture(mesh, [points], "directional", 0.16, False, 0, None, 0)
    draft = brush.edit(mesh, draft, strokes, support, "directional", 0)
    payload = session.document, session.resources.snapshot()
    candidate, findings = fit.fit(draft, Options(3), payload, NativeCancellation(session.engine))
    assert len(candidate.surface.curves) == 3
    assert len(findings) == 2


MAIN = [(-0.48, 0, 0.51), (0.48, 0, 0.51)]
CHILD = [(0, 0, 0.51), (0, 0.45, 0.51)]


def run(session, operation, **kwargs):
    token = session.command("muscle.paint." + operation, **kwargs)
    session.wait()
    state = session.command("muscle.paint.status")
    job = session.scheduler.registry.by_id[token]
    assert job.state == "succeeded", job.error
    return state


def start(guide):
    session, _ = guide
    session.command("muscle.paint.new", name="Pectoral")
    run(session, "stroke", width=0.2, points=MAIN)
    return session


def test_generate_update_cleanup(guide):
    session = start(guide)
    state = run(session, "generate", count=6)
    assert not any(f["missed"] for f in state["findings"])
    key = state["membrane"]
    before = session.document.object(key)
    state = run(session, "update", count=4)
    assert state["membrane"] == key
    assert len(session.document.objects) == 5
    assert len(session.document.object(key).curves) == 4
    session.command("undo")
    assert session.document.object(key) == before
    session.command("redo")
    assert len(session.document.object(key).curves) == 4


def test_real_branch(guide):
    session = start(guide)
    run(session, "stroke", points=CHILD, width=0.12)
    state = run(session, "generate", count=5)
    sheet = session.document.object(state["membrane"])
    assert len(sheet.curves) == 5
    assert len(sheet.main) + len(sheet.branches[0].curves) == 5
    assert len(session.document.junctions) == len(sheet.branches[0].curves)
    assets = [session.document.object(u.curve).result.asset for u in sheet.curves]
    assert all(session.resources.paths[key].capture for key in assets)


def test_session_history(guide):
    session, _ = guide
    revision = session.document.revision
    start(guide)
    run(session, "stroke", points=CHILD, width=0.2, mode="clearance", clearance=0.002)
    assert session.document.revision == revision
    state = run(session, "generate", count=2)
    session.command("undo")
    assert state["membrane"] not in session.document.registry.records
    assert len(session.muscle_paint.current().strokes) == 2
    session.command("undo")
    assert len(session.muscle_paint.current().strokes) == 1
    session.command("undo")
    assert not session.muscle_paint.current().strokes



def failure(session, op, **options):
    cursor = session.history.cursor
    key = session.command("muscle.paint." + op, **options)
    session.wait()
    job = session.scheduler.registry.by_id[key]
    assert job.state == "failed", job.state
    assert session.history.cursor == cursor
    return job.error


def test_illegal_topology_is_atomic(guide):
    session = start(guide)
    state = run(session, "generate")
    before = session.document.objects
    assert state["count"] == 2
    run(session, "stroke", points=[(0, 0.4, 0.51), (0.4, 0.4, 0.51)], width=0.1)
    assert "Connect stroke" in failure(session, "update")
    assert session.document.objects == before
    session.command("undo")
    run(session, "stroke", points=[*MAIN, MAIN[0]], width=0.1)
    assert "Open stroke" in failure(session, "update")
    assert session.document.objects == before


def test_shared_rail_blocked(guide):
    session = start(guide)
    state = run(session, "generate", count=3)
    keys = session.muscle_paint.current().generated
    session.command("membrane.create", name="Independent consumer", fibers=[keys[0], keys[-1]])
    session.wait()
    before = session.document.objects
    run(session, "stroke", mode="clearance", clearance=0.012, width=0.42, points=MAIN)
    assert "Independent consumer" in failure(session, "update", count=3)
    assert session.document.objects == before
    assert session.muscle_paint.current().membrane == state["membrane"]


def test_cleanup_preserves_control_follower(guide):
    session = start(guide)
    run(session, "generate", count=6)
    fibers = session.muscle_paint.current().generated
    control = session.command("control.create", entity=session.document.entities[0].id)
    session.command("control.follow", control=control, entity=fibers[1])
    session.wait()
    run(session, "update", count=4)
    assert session.document.control(control).follow == fibers[1]
    assert fibers[1] in session.document.registry.records
    assert fibers[4] not in session.document.registry.records


def test_manual_edit_and_deletion_restore_draft(guide):
    session = start(guide)
    state = run(session, "generate", count=3)
    curve = session.document.object(session.muscle_paint.current().generated[0])
    session.command("curve.point.update", curve=curve.id, point=curve.points[0].id, clearance=0.01)
    session.wait()
    assert not session.muscle_paint.drafts
    session.command("undo")
    assert session.muscle_paint.current().membrane == state["membrane"]
    session.command("object.delete", target=state["membrane"])
    assert not session.muscle_paint.drafts
    session.command("undo")
    assert session.muscle_paint.current().membrane == state["membrane"]


@pytest.mark.parametrize("choice", [0, 1])
def test_branch_roots_are_numeric_and_undoable(guide, choice):
    session = start(guide)
    state = run(session, "stroke", points=[(0, -0.4, 0.51), (0, 0.4, 0.51)], width=0.1)
    a, b = state["roots"]
    assert a["position"] != b["position"]
    assert all(type(x) is float for row in (a, b) for x in row["position"])
    session.command("muscle.paint.root", index=1, choice=choice)
    selected = session.command("muscle.paint.status")["roots"]
    assert [r["choice"] for r in selected if r["selected"]] == [choice]
    session.command("undo")
    assert session.command("muscle.paint.status")["roots"] == [a, b]
    session.command("redo")
    assert session.command("muscle.paint.status")["roots"] == selected


def test_branch_counts_and_choices(guide):
    session = start(guide)
    run(session, "stroke", points=[(0, -0.4, 0.51), (0, 0.4, 0.51)], width=0.1)
    assert "Choose a highlighted root" in failure(session, "generate")
    session.command("muscle.paint.root", index=1, choice=1)
    assert "at least 4" in failure(session, "generate", count=3)
    result = run(session, "generate", count=4)
    assert len(session.document.object(result["membrane"]).branches) == 1


def test_failed_creation_and_saved_paths(guide, tmp_path):
    from anthroforge.application import storage

    session = start(guide)
    state = run(session, "generate", count=3)
    name = tmp_path / "paint.anthroforgex"
    session.command("save", path=str(name), blocked_policy="wait")
    doc, resources = storage.read_package(name, session.engine)
    curve = doc.object(state["membrane"]).curves[0].curve
    assert resources.paths[doc.object(curve).result.asset].capture
    with pytest.raises(ValueError):
        session.command("tissue.create", source=state["membrane"], name="")
    assert session.muscle_paint.active
    session.command("tissue.create", source=state["membrane"])
    assert not session.muscle_paint.drafts


def test_advisory_flow(guide):
    session = start(guide)
    run(session, "stroke", points=[(0, -0.08, 0.51), (0, 0.08, 0.51)], mode="redraw", width=0.1)
    state = run(session, "generate", count=2)
    assert state["findings"][1]["measured"] > 85
    assert state["findings"][1]["missed"]
    assert state["membrane"]



def test_shared_consumer_acquired_in_flight(guide):
    session = start(guide)
    run(session, "generate", count=6)
    keys = session.muscle_paint.current().generated
    control = session.command("control.create", entity=session.document.entities[0].id)
    job = session.command("muscle.paint.update", count=4)
    session.command("control.follow", control=control, entity=keys[1])
    session.wait()
    assert session.scheduler.registry.by_id[job].state != "succeeded"
    assert session.muscle_paint.current().generated == keys
    run(session, "update", count=4)
    assert session.document.control(control).follow == keys[1]
    assert keys[4] not in session.document.registry.records


def test_mixed_layers_and_cancel(guide):
    session = start(guide)
    before = session.history.cursor
    with pytest.raises(ValueError, match="mix checkpoints"):
        session.command("muscle.paint.stroke", points=MAIN, layer="other")
    session.command("muscle.paint.generate", count=8)
    session.command("muscle.paint.cancel")
    session.wait()
    assert session.history.cursor == before
    assert not session.muscle_paint.current().generated


def test_two_drafts_and_undo(guide):
    session = start(guide)
    first = session.muscle_paint.active
    other = session.command("muscle.paint.new", name="Other")
    run(session, "stroke", points=MAIN[::-1], width=0.15)
    session.command("muscle.paint.select", painting=first)
    assert len(session.muscle_paint.current().strokes) == 1
    session.command("muscle.paint.discard")
    session.command("muscle.paint.select", painting=other)
    assert session.muscle_paint.current().name == "Other"


def test_perimeter_changes_width_and_preserves_flow(guide):
    from anthroforge.application.muscle_paint.strips import resolve

    session = start(guide)
    stroke = [(x, 0.1, z) for x, _, z in MAIN]
    run(session, "stroke", mode="add", width=0.1, points=stroke)
    part, = resolve(session.muscle_paint.current().strokes)
    assert part.width[5, 1] > 0.14
    run(session, "stroke", mode="erase", width=0.12, points=stroke)
    trimmed, = resolve(session.muscle_paint.current().strokes)
    assert trimmed.width[5, 1] < 0.055
    assert (part.flow == trimmed.flow).all()


def test_branch_update_and_undo(guide):
    session = start(guide)
    run(session, "stroke", width=0.12, points=CHILD)
    state = run(session, "generate", count=6)
    initial = session.document.object(state["membrane"])
    run(session, "update", count=4)
    after = session.document.object(initial.id)
    assert after.branches[0].id == initial.branches[0].id
    assert len(after.main) == len(after.branches[0].curves) == 2
    session.command("undo")
    assert session.document.object(initial.id) == initial


def test_advisory_bone_collision(guide):
    session = start(guide)
    run(session, "stroke", points=CHILD, width=0.5, mode="clearance", clearance=-0.035)
    state = run(session, "generate", count=3)
    session.command("issues.recheck", provider="fiber_collisions.v1")
    session.wait()
    issues = session.command("issues.list")["records"]
    assert state["membrane"]
    assert any(row["code"] == "FIBER_COLLISION" for row in issues), issues



def ridge(request):
    import numpy as np

    from anthroforge.application.skin_draft_build import DraftOutput

    source = request.capture.sources[0]
    vertices = [(x, y, 0.55 - 0.25 * abs(y)) for x in (-1, 1) for y in (-0.6, 0, 0.6)]
    faces = [0, 3, 4, 0, 4, 1, 1, 4, 5, 1, 5, 2]
    mesh = source.mesh.engine.create_mesh(vertices, faces, [0, 3, 6, 9, 12])
    metadata = dict(construction=dict(enclosures=[dict(entity=source.identity.owner)]))
    data = dict(face_contributors=np.ones((4, 1), dtype=np.uint64))
    return DraftOutput(mesh, metadata, material=data)


def test_crest_between_rails(session, monkeypatch):
    from tests.test_skin_jobs import mock_builder

    imported(session, monkeypatch)
    mock_builder(monkeypatch, ridge)
    build(session)
    session.command("muscle.paint.new")
    points = [(-0.42, 0, 0.55), (0.42, 0, 0.55)]
    run(session, "stroke", width=0.36, points=points)
    first = run(session, "generate", count=2, tolerance=0.009)
    second = run(session, "update", tolerance=0.009)
    assert first["findings"][0]["measured"] > 0.03
    assert second["count"] == 3
    assert second["findings"][0]["measured"] < 0.009


def test_explicit_gap_needs_reconnection(guide):
    session, _ = guide
    session.command("muscle.paint.new")
    segments = [[MAIN[0], (-0.01, 0, 0.51)], [(0.01, 0, 0.51), MAIN[1]]]
    run(session, "stroke", segments=segments, width=0.2)
    assert "Connect stroke" in failure(session, "generate")
    run(session, "stroke", points=[(-0.08, 0, 0.51), (0.08, 0, 0.51)], width=0.2)
    assert run(session, "generate", count=2)["count"] == 2


def obstruction(engine, low, high):
    vertices = [(x, y, 0.7) for x in (-0.7, 0.7) for y in (low, high)]
    return engine.create_mesh(vertices, [0, 2, 3, 0, 3, 1], [0, 3, 6])


def test_occlusion_clips_brush_edges(guide):
    from anthroforge.core.entities import IDENTITY

    session, _ = guide
    session.command("muscle.paint.new")
    mask = obstruction(session.engine, 0.06, 0.25)
    view = dict(eye=[0, 0, 2], perspective=False, direction=[0, 0, -1],
                occluders=[(mask, IDENTITY)])
    run(session, "stroke", points=MAIN, width=0.2, view=view)
    stroke, = session.muscle_paint.current().strokes
    assert all(left == 0.1 and right < 0.061 for left, right in stroke.widths)
    view["occluders"] = [(obstruction(session.engine, -0.25, 0.25), IDENTITY)]
    cursor = session.history.cursor
    run(session, "stroke", points=MAIN, width=0.2, view=view)
    assert session.history.cursor == cursor


def test_two_branches_share_one_budget(guide):
    session = start(guide)
    for x in (-0.22, 0.22):
        run(session, "stroke", points=[(x, y, z) for _, y, z in CHILD], width=0.12)
    assert "at least 6" in failure(session, "generate", count=5)
    state = run(session, "generate", count=6)
    sheet = session.document.object(state["membrane"])
    assert len(sheet.main) == 2
    assert [len(b.curves) for b in sheet.branches] == [2, 2]
    assert len(session.document.junctions) == 4


def test_noop_clearance_and_discard(guide):
    session = start(guide)
    cursor = session.history.cursor
    run(session, "stroke", mode="clearance", points=MAIN, width=0.2, clearance=0)
    assert cursor == session.history.cursor
    session.command("muscle.paint.discard")
    session.command("undo")
    assert not session.muscle_paint.drafts


def test_negative_clearance_and_material(guide):
    import numpy as np

    session = start(guide)
    run(session, "stroke", mode="clearance", points=CHILD, width=0.4, clearance=-0.015)
    state = run(session, "generate", count=3, tolerance=0.0002)
    sheet = session.document.object(state["membrane"])
    fiber = session.document.object(sheet.curves[1].curve)
    path = session.resources.paths[fiber.result.asset]
    assert len(path.material) > len(fiber.points)
    assert np.max(path.material[:, 2] - path.path.array()[:, 2]) > 0.009
    assert abs(fiber.points[0].clearance) < 1e-8


def test_balanced_comparison_and_reversal():
    import numpy as np

    samples = [fit.Sample("shape", 1.1, 1, 0, 0, ()), fit.Sample("direction", 11, 10, 0, 0, ())]
    assert fit.score(samples) == (1.1, 1.1)
    for error in [fit.Sample("shape", 1.6, 1, 0, 0, ()), fit.Sample("direction", 16, 10, 0, 0, ())]:
        assert fit.score(samples) < fit.score([error, samples[1]])
    assert fit.angles(np.array([1, 0, 0]), np.array([-1, 0, 0])) == 0



def test_fit_markers_remain_numeric_after_guide_motion(guide):
    session = start(guide)
    run(session, "generate", count=4)
    draft, mesh = session.muscle_paint.current(), guide[1]
    offset = np.array([0., 0., .3])
    faces = mesh.array(3).ravel()
    starts = np.arange(0, len(faces) + 1, 3)
    moved = session.engine.create_mesh(mesh.array(0) + offset, faces, starts)
    after = lifetime.transport(draft, mesh, moved, "translated")
    assert len(after.findings) == 2
    for old, new in zip(draft.findings, after.findings, strict=True):
        np.testing.assert_allclose(new["position"], old["position"] + offset, atol=1e-7)
        assert all(type(x) is float for x in new["position"])


def test_rigid_support_motion(guide):
    session = start(guide)
    before = session.muscle_paint.current()
    old, _, ids = project(guide[1], np.array(before.strokes[0].points))
    bone = session.document.entities[0].id
    session.command("scp.transform", entity=bone, values=[0, 0, 0.3, 0, 0, 0, 1, 1, 1])
    session.wait()
    draft = session.muscle_paint.current()
    mesh = session.assets[draft.asset].mesh
    delta = mesh.array(0)[ids[:, 0]] - guide[1].array(0)[ids[:, 0]]
    np.testing.assert_allclose(draft.strokes[0].points, old + delta, atol=1e-7)
    assert delta[0, 2] > 0.29 and draft.strokes[0].width == before.strokes[0].width


def test_undo_pending_fit(guide):
    session = start(guide)
    session.command("muscle.paint.generate", count=10)
    session.command("undo")
    session.wait()
    assert not session.muscle_paint.current().generated
    assert not session.muscle_paint.current().strokes
    session.command("redo")
    assert len(session.muscle_paint.current().strokes) == 1
    assert not session.muscle_paint.current().generated


def test_reverse_and_keep_separate(guide):
    session = start(guide)
    run(session, "stroke", points=MAIN[::-1], width=0.2)
    run(session, "generate", count=3)
    run(session, "stroke", points=MAIN[::-1], width=0.2, separate=True)
    assert "stroke 3" in failure(session, "update", count=3)


def test_old_view_and_guide_revision(guide):
    session = start(guide)
    with pytest.raises(ValueError, match="changed"):
        session.command("muscle.paint.stroke", points=MAIN, revision=-1)
    first = session.muscle_paint.active
    session.command("muscle.paint.generate", count=6)
    session.command("muscle.paint.new", name="Second")
    session.wait()
    assert session.muscle_paint.active != first
    assert not session.document.objects


def test_unapplied_draft_stays_out_of_project(guide, tmp_path):
    session = start(guide)
    state = run(session, "generate", count=2)
    file = str(tmp_path / "temporary.anthroforgex")
    session.command("save", path=file, blocked_policy="wait")
    run(session, "stroke", mode="clearance", clearance=0.01, width=0.2, points=MAIN)
    assert session.document.revision == session.saved_revision
    session.command("open", path=file)
    session.wait()
    assert session.document.object(state["membrane"]).result.asset
    assert not session.muscle_paint.drafts



def test_raised_layer_and_undo_tissue(guide):
    session = start(guide)
    state = run(session, "generate", count=3)
    tissue = session.command("tissue.create", source=state["membrane"])
    session.wait()
    assert session.document.object(tissue).final_result.asset
    layers = session.command("guide.inspect")["checkpoints"]
    assert layers[1]["current"], [(j.label, j.error) for j in session.scheduler.jobs if j.error]
    session.command("undo")
    assert not session.muscle_paint.active
    assert session.document.object(state["membrane"]).result.asset


def test_shape_changes_and_suspension(guide):
    from anthroforge.application.muscle_paint.lifetime import transport
    from anthroforge.native import construction

    session = start(guide)
    mesh = guide[1]
    draft = session.muscle_paint.current()
    xyz = mesh.array(0).copy()
    xyz[draft.support[0][0], 2] += 0.07
    changed = construction.deformed(mesh, xyz, 0)
    assert transport(draft, mesh, changed, "new") is None


def test_crossing_branches_rejected(guide):
    session = start(guide)
    run(session, "stroke", points=CHILD, width=0.14)
    run(session, "stroke", points=[(0.04, y, z) for _, y, z in CHILD], width=0.14)
    assert "overlap" in failure(session, "generate", count=6).lower()
    assert not session.document.objects


def test_headless_inspection(guide):
    import json

    session = start(guide)
    before = session.history.cursor
    values = session.command("muscle.paint.inspect")
    assert len(values["parts"][0]["edges"]) >= 2
    assert values["strokes"][0]["mode"] == "directional"
    json.dumps(values, allow_nan=False)
    assert session.history.cursor == before



def test_paint_on_raised_tissue(guide):
    from anthroforge.core.entities import IDENTITY

    session = start(guide)
    base = run(session, "generate", count=3)
    session.command("tissue.create", source=base["membrane"])
    session.wait()
    layer = session.document.guiding_surface.layers[1]
    session.command("guide.checkpoint.select", checkpoint=layer.id)
    session.command("muscle.paint.new", name="Cover")
    mesh = session.assets[layer.stage.asset].mesh
    path = [session.engine.pick(mesh, IDENTITY, (x, 0, 3), (0, 0, -1))[4:7] for x in (-0.2, 0, 0.2)]
    run(session, "stroke", width=0.15, points=path)
    state = run(session, "generate", count=3)
    assert session.document.object(state["membrane"]).support_layer == layer.id



def test_unchanged_update_keeps_document_and_history(guide):
    session = start(guide)
    run(session, "generate", count=3)
    accepted = session.document
    cursor = session.history.cursor
    run(session, "update", count=3)
    assert session.document is accepted
    assert session.history.cursor == cursor



def test_trim_end_and_redraw(guide):
    session = start(guide)
    before = session.command("muscle.paint.inspect")["parts"][0]["edges"]
    run(session, "stroke", points=[MAIN[1], (0.26, 0, 0.51)], width=0.2, mode="end")
    ends = session.command("muscle.paint.inspect")["parts"][0]["edges"]
    assert ends[0] == before[0] and ends[-1][0][0] == pytest.approx(0.26, abs=0.001)
    run(session, "stroke", points=CHILD, mode="redraw", width=0.2)
    assert session.command("muscle.paint.inspect")["parts"][0]["edges"] == ends
    assert run(session, "generate", count=2)["count"] == 2


def test_unchanged_shared_interiors_allow_update(guide):
    session = start(guide)
    run(session, "generate", count=5)
    keys = session.muscle_paint.current().generated
    session.command("membrane.create", name="Other", fibers=list(keys[1:-1]))
    session.wait()
    before = session.document
    run(session, "update", count=5)
    assert session.document is before


def preview_input(session, path):
    return inputs(session, [path], "directional", .2, False, 0, 0, None)


def test_preview_is_disposable_and_coalesced(guide):
    session = start(guide)
    service = session.muscle_paint
    preview, draft, cursor = service.preview, service.current(), session.history.cursor
    preview.start()
    for x in (.1, .2, .3):
        preview.request(preview_input(session, [MAIN[0], (x, 0, .51)]))
    session.wait()
    preview.pump()
    session.wait()
    assert preview.accepted == 3 and service.display() is preview.ribbon
    assert service.current() is draft and session.history.cursor == cursor
    preview.clear()
    assert service.display() is draft.ribbon


def test_seal_ignores_late_preview_and_preserves_one_undo(guide):
    session = start(guide)
    service = session.muscle_paint
    preview, draft, cursor = service.preview, service.current(), session.history.cursor
    preview.start()
    gesture = preview.gesture
    preview.request(preview_input(session, MAIN))
    run(session, "stroke", points=MAIN, width=.2, mode="clearance", clearance=.001)
    preview.install(gesture, 99, replace(draft, revision=99))
    preview.pump()
    assert preview.ribbon is None and session.history.cursor == cursor + 1
    session.command("undo")
    assert service.current().ribbon is draft.ribbon


AWAY = [(-.18, .35, .51), (.18, .35, .51)]
EDGE = [(-.18, .1, .51), (.18, .1, .51)]


@pytest.mark.parametrize("mode,height", [("add", 0), ("erase", 0),
                                         ("clearance", .003), ("clearance", -.003)])
def test_missed_edit_keeps_the_accepted_fit_and_redo(guide, mode, height):
    session = start(guide)
    state = run(session, "generate", count=4)
    before = session.muscle_paint.current()
    cursor = session.history.cursor
    run(session, "stroke", mode="add", points=EDGE, width=.08)
    enlarged = session.muscle_paint.current()
    session.command("undo")
    result = run(session, "stroke", mode=mode, points=AWAY, width=.05, clearance=height)
    assert session.muscle_paint.current() is before
    assert session.history.cursor == cursor and not result["changed"]
    assert result["findings"] == state["findings"] and result["membrane"] == state["membrane"]
    session.command("redo")
    assert session.muscle_paint.current() is enlarged


def test_contained_and_repeated_add_leave_history_alone(guide):
    session = start(guide)
    cursor = session.history.cursor
    run(session, "stroke", mode="add", points=MAIN, width=.04)
    assert session.history.cursor == cursor
    run(session, "stroke", mode="add", points=EDGE, width=.08)
    enlarged = session.muscle_paint.current()
    run(session, "stroke", mode="add", points=EDGE, width=.08)
    assert session.muscle_paint.current() is enlarged
    assert session.history.cursor == cursor + 1


@pytest.mark.parametrize("mode", ["erase", "clearance"])
def test_missed_edit_cannot_affect_a_future_extension(guide, mode):
    session, _ = guide
    session.command("muscle.paint.new", name="Extend")
    run(session, "stroke", points=[MAIN[0], (0, 0, .51)], width=.2)
    run(session, "stroke", mode=mode, points=[(.2, 0, .51), (.35, 0, .51)],
        clearance=.003, width=.04)
    run(session, "stroke", points=[(-.1, 0, .51), MAIN[1]], width=.2)
    part, = session.muscle_paint.current().ribbon.parts
    assert not part.height
    assert part.xyz[-1, 0] > .45


def test_mixed_edit_remembers_only_the_run_on_the_ribbon(guide):
    session = start(guide)
    run(session, "stroke", mode="add", segments=[AWAY, EDGE], width=.08)
    mixed = session.muscle_paint.current()
    session.command("undo")
    run(session, "stroke", mode="add", points=EDGE, width=.08)
    assert session.muscle_paint.current() == mixed


@pytest.fixture
def focused(guide, monkeypatch):
    from anthroforge.application import guide_correspondence

    session, mesh = guide
    key = session.document.entities[0].id
    session.command("workspace.create", name="Main only", members=[key], children=False)
    session.wait()
    centers = mesh.array(0)[mesh.array(3)].mean(axis=1)

    def owners(payload, faces):
        return (key,) if centers[faces, 1].min() < .2 else ("outside",)

    monkeypatch.setattr(guide_correspondence, "patch_contributors", owners)
    session.command("muscle.paint.new", name="Focused")
    return session


@pytest.mark.parametrize("segments", [[AWAY], [MAIN, AWAY], [AWAY, MAIN]])
def test_focused_workspace_checks_each_new_run(focused, segments):
    session = focused
    assert "outside" in failure(session, "stroke", points=AWAY)
    run(session, "stroke", points=MAIN, width=.1)
    before = session.muscle_paint.current()
    assert "outside" in failure(session, "stroke", segments=segments, width=.05)
    assert session.muscle_paint.current() is before


def test_focused_preview_cannot_show_an_outside_stroke(focused):
    session = focused
    run(session, "stroke", points=MAIN, width=.1)
    service = session.muscle_paint
    before = service.current()
    service.preview.start()
    service.preview.request(inputs(session, [AWAY], "directional", .04, False, 0, 0, None))
    session.wait()
    assert service.display() is before.ribbon
    assert service.current() is before
    service.preview.clear()


@pytest.mark.parametrize("mode", ["add", "erase", "clearance"])
def test_partial_refinement_stops_at_the_original_ribbon_end(guide, mode):
    from anthroforge.application.muscle_paint.layout import offsets

    session, _ = guide
    session.command("muscle.paint.new", name="Partial")
    run(session, "stroke", points=[MAIN[0], (0, 0, .51)], width=.2)
    y = 0 if mode == "clearance" else .1
    run(session, "stroke", mode=mode, points=[(-.25, y, .51), (.35, y, .51)],
        width=.12, clearance=.003)
    run(session, "stroke", points=[(-.1, 0, .51), MAIN[1]], width=.2)
    part, = session.muscle_paint.current().ribbon.parts
    effect = offsets(part, part.xyz, part.normals) if mode == "clearance" else part.width[:, 1] - .1
    assert np.max(np.abs(effect[part.xyz[:, 0] < -.05])) > .001
    np.testing.assert_allclose(effect[part.xyz[:, 0] > .01], 0, atol=1e-8)


def test_refinements_follow_rigid_motion(guide):
    from anthroforge.application.muscle_paint import layout

    session = start(guide)
    run(session, "stroke", mode="add", points=EDGE, width=.08)
    run(session, "stroke", mode="clearance", points=MAIN, width=.15, clearance=.003)
    draft, mesh = session.muscle_paint.current(), guide[1]
    shift = np.array([1., -.5, .25])
    moved = session.engine.create_mesh(mesh.array(0) + shift, mesh.array(1), mesh.array(2))
    after = lifetime.transport(draft, mesh, moved, "shifted")
    current, = after.ribbon.parts
    before, = draft.ribbon.parts
    np.testing.assert_allclose(current.width, before.width, atol=1e-8)
    assert np.max(layout.offsets(current, current.xyz, current.normals)) > .0029


def test_mixed_outside_preview_clears_an_earlier_prefix(focused):
    service = focused.muscle_paint
    service.preview.start()
    service.preview.request(preview_input(focused, MAIN))
    focused.wait()
    assert service.display() is not None
    arguments = inputs(focused, [MAIN, AWAY], "directional", .05, False, 0, 0, None)
    service.preview.request(arguments)
    focused.wait()
    assert service.display() is None
    assert not service.current().strokes
    service.preview.clear()


def test_interior_erase_is_still_an_error(guide):
    session = start(guide)
    draft = session.muscle_paint.current()
    error = failure(session, "stroke", mode="erase", points=MAIN, width=.05)
    assert "Interior holes" in error
    assert session.muscle_paint.current() is draft


def closed_path():
    t = np.linspace(0, 2 * np.pi, 60)
    return [(x, y, .51) for x, y in zip(.14 * np.cos(t), .3 + .14 * np.sin(t), strict=True)]


def test_closed_second_stroke_keeps_the_open_ribbon_and_blocks_fit(guide):
    from anthroforge.desktop.muscle_paint_scene import Scene

    session = start(guide)
    service = session.muscle_paint
    original, = service.current().ribbon.parts
    run(session, "stroke", points=closed_path(), width=.05)
    scene = Scene()
    scene.rebuild(service, service.display())
    assert {r["id"] for r in scene.records} >= {"muscle-paint:fill", "muscle-paint:loop"}
    part, = service.display().parts
    np.testing.assert_array_equal(part.patch.points, original.patch.points)
    assert len(service.current().strokes) == 2
    assert "Open stroke 2" in failure(session, "generate", count=4)


def test_opening_a_loop_keeps_its_index_and_history(guide):
    session = start(guide)
    run(session, "stroke", points=closed_path(), width=.05)
    before = session.muscle_paint.current()
    end = closed_path()[-1]
    run(session, "stroke", mode="end", index=1, points=[end, (.25, .30, .51)], width=.05)
    after = session.muscle_paint.current()
    assert "Connect stroke 2" in after.ribbon.correction
    assert [p.index for p in after.ribbon.parts] == [0, 1]
    session.command("undo")
    assert session.muscle_paint.current() is before and len(before.ribbon.parts) == 1
    session.command("redo")
    assert session.muscle_paint.current() is after


def test_loop_first_does_not_reindex_the_next_open_stroke(guide):
    session, _ = guide
    session.command("muscle.paint.new", name="Loop")
    run(session, "stroke", points=closed_path(), width=.05)
    run(session, "stroke", points=MAIN, width=.1)
    result = session.command("muscle.paint.inspect")
    assert "Open stroke 1" in result["correction"]
    assert [p["stroke"] for p in result["parts"]] == [1]
    assert "Open stroke 1" in failure(session, "generate", count=4)


def test_closed_preview_identifies_the_ends_before_release(guide):
    from anthroforge.desktop.muscle_paint_scene import Scene

    session, _ = guide
    session.command("muscle.paint.new", name="Loop preview")
    service = session.muscle_paint
    service.preview.start()
    service.preview.request(preview_input(session, closed_path()))
    session.wait()
    scene = Scene()
    scene.rebuild(service, service.display())
    assert {r["id"] for r in scene.records} == {"muscle-paint:loop", "muscle-paint:end"}
    assert not service.current().strokes
    service.preview.clear()
    assert service.display() is None


@pytest.mark.parametrize("count,description", [(1, "1 mirror."), (5, "5 mirrors.")])
def test_blocked_update_summarizes_mirrors_and_suggests_recovery(guide, monkeypatch, count,
                                                                 description):
    from anthroforge.application.muscle_paint import construction
    from anthroforge.core.mirroring import MirrorInstance

    session = start(guide)
    run(session, "generate", count=4)
    before = session.document
    users = {MirrorInstance("source", str(i)).id for i in range(count)}
    monkeypatch.setattr(construction, "outsiders", lambda *_: users)
    run(session, "stroke", mode="clearance", clearance=.012, width=.42, points=MAIN)
    error = failure(session, "update", count=4)
    assert "Fiber 1.1" in error and description in error and "Undo" in error
    assert "mirror/" not in error and len(error) <= 90
    assert session.document == before


def test_shared_consumer_names_are_readable_and_bounded(guide, monkeypatch):
    from anthroforge.application.muscle_paint import construction

    session = start(guide)
    run(session, "generate", count=4)
    draft = session.muscle_paint.current()
    control = session.command("control.create", entity=session.document.entities[0].id)
    users = {control, "mirror/rule/source", "unresolved-reference"}
    monkeypatch.setattr(construction, "outsiders", lambda *_: users)
    with pytest.raises(ValueError) as blocked:
        construction.check_shared(session.document, draft, set(draft.generated))
    message = str(blocked.value)
    assert session.document.control(control).name in message and "1 mirror" in message
    assert "unresolved-reference" not in message and "current count" in message


def test_unused_exclusive_fiber_and_layout_share_one_undo_step(guide):
    session = start(guide)
    run(session, "generate", count=4)
    before = session.muscle_paint.current()
    run(session, "update", count=3)
    after = session.muscle_paint.current()
    removed, = set(before.generated) - set(after.generated)
    assert before.membrane == after.membrane and removed not in session.document.registry.records
    session.command("undo")
    assert session.muscle_paint.current() is before
    assert removed in session.document.registry.records
    session.command("redo")
    assert session.muscle_paint.current() is after
    assert removed not in session.document.registry.records


@pytest.mark.parametrize("reverse", [False, True])
def test_same_direction_bridge_ignores_a_bend_beyond_its_end(guide, reverse):
    session, _ = guide
    session.command("muscle.paint.new", name="Bridge")
    run(session, "stroke", points=[MAIN[0], (-.15, 0, .51)], width=.15)
    far = [(.04, 0, .51), (.15, 0, .51), (.33, .26, .51)]
    run(session, "stroke", points=far[::-1] if reverse else far, width=.15)
    assert "Connect stroke" in session.muscle_paint.current().ribbon.correction
    end = session.muscle_paint.current().strokes[1].points[0 if reverse else -1]
    run(session, "stroke", points=[(-.23, 0, .51), (.09, 0, .51)], width=.15)
    result = session.muscle_paint.current().ribbon
    assert not result.correction and len(result.parts) == 1
    np.testing.assert_allclose(result.parts[0].xyz[-1], end, atol=1e-8)
