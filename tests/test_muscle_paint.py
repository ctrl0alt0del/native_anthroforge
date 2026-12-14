"""Construct actual geodesic Membranes on a controlled native guide."""

import pytest

from anthroforge.application.muscle_paint import brush, fit
from anthroforge.application.muscle_paint.model import Draft, Options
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
    draft = Draft("Pectoral", session.document.guiding_surface.active, session.document.guiding_surface.drawing.stage.asset)
    points = [(-0.3, 0, 0.51), (0.3, 0, 0.51)]
    strokes, support = brush.gesture(mesh, [points], "directional", 0.16, False, 0, None, 0)
    draft = brush.edit(draft, strokes, support, "directional", 0)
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
    assert all(session.resources.paths[session.document.object(u.curve).result.asset].capture for u in sheet.curves)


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
    name = tmp_path / "paint.anthroforge"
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
    with pytest.raises(ValueError, match="mix guide layers"):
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

