"""Envelope publication belongs to its initiating undo action and owned project revision."""

import json
from dataclasses import replace

import numpy as np

from anthroforge.application import skin_evaluation, storage
from anthroforge.application.skin_draft_build import DraftOutput
from tests.graph_fixtures import add_graph

MOCK_MARGIN = 0.005


def outward(mesh):
    """Vertices moved along their area-weighted normals, so the mock envelope encloses its bone
    the way a built one does; curved bones then keep a separating plane for kinetic transport."""
    vertices, triangles = mesh.array(0), mesh.array(3).reshape(-1, 3)
    corners = vertices[triangles]
    faces = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normals = np.zeros_like(vertices)
    for column in range(3):
        np.add.at(normals, triangles[:, column], faces)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    return vertices + MOCK_MARGIN * normals / np.where(lengths > 0, lengths, 1)


def captured_draft(request):
    """Job ownership tests use a bounded source mesh; numerical qualification is separate."""
    details = dict(quality=dict(unavailable=["mesh_quality", "coverage", "source_intersections"]))
    from anthroforge.native import construction, tissue_inflation

    source = request.capture.sources[0]
    mesh = tissue_inflation.source(source.mesh, source.frame, request.cancel)
    mesh = construction.deformed(mesh, outward(mesh), request.cancel)
    details["construction"] = dict(enclosures=[dict(entity=source.identity.owner)])
    masks = np.ones((mesh.counts[3], 1), dtype=np.uint64)
    return DraftOutput(mesh, details, material=dict(face_contributors=masks))


def mock_builder(monkeypatch, build=captured_draft):
    current = skin_evaluation.BUILDERS["AVBD"]
    monkeypatch.setitem(skin_evaluation.BUILDERS, "AVBD", replace(current, build=build))


def imported(session, monkeypatch):
    mock_builder(monkeypatch)
    entity = add_graph(session, "box")
    session.wait()
    return entity


def build(session):
    target = session.document.guiding_surface.layers[-1].id
    key = session.command("guide.checkpoint.build", checkpoint=target)
    session.wait()
    job = session.scheduler.registry.by_id[key]
    assert job.state == "succeeded", job.error
    stage = session.document.guiding_surface.layers[-1].stage
    assert stage.asset in session.assets and stage.data in session.resources.skin
    return stage


def test_envelope_build_undo_redo_and_binding_ownership(session, monkeypatch):
    bone = imported(session, monkeypatch)
    before = session.document
    stage = build(session)
    data = session.resources.skin[stage.data]
    metadata = json.loads(data.metadata)
    assert metadata["builder"] == "AVBD"
    bone_vertices = session.assets[session.document.entity(bone).result.asset].mesh.counts[0]
    assert data.arrays["source_vertices"].shape == (bone_vertices, 3)
    assert len(data.arrays["weights"]) == session.assets[stage.asset].mesh.counts[0]
    session.command("undo")
    assert session.document.skin == before.skin
    session.command("redo")
    session.wait()
    assert session.document.guiding_surface.layers[-1].stage == stage


def test_envelope_roundtrip_without_startup_rebuild(session, monkeypatch, tmp_path):
    imported(session, monkeypatch)
    stage = build(session)
    path = tmp_path / "skin.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    session.wait()
    document, resources = storage.read_package(path, session.engine)
    assert document.guiding_surface.layers[-1].stage == stage
    assert resources.skin[stage.data].digest == session.resources.skin[stage.data].digest
    assert resources.meshes[stage.asset].mesh.counts == session.assets[stage.asset].mesh.counts


def test_failed_rebuild_keeps_accepted_envelope(session, monkeypatch):
    imported(session, monkeypatch)
    stage = build(session)

    def fail(request):
        raise ValueError("Numerical worker failed")

    mock_builder(monkeypatch, fail)
    key = session.command("guide.checkpoint.build",
        checkpoint=session.document.guiding_surface.layers[0].id)
    session.wait()
    assert session.scheduler.registry.by_id[key].state == "failed"
    assert session.document.guiding_surface.layers[-1].stage == stage
    assert stage.asset in session.assets and stage.data in session.resources.skin


def test_envelope_findings_are_advisory_and_owned_by_accepted_revision(session, monkeypatch):
    imported(session, monkeypatch)
    previous = session.document.guiding_surface.layers[-1].stage
    stage = build(session)
    rows = session.issues.presentation.query({"provider": "skin.v1"})["records"]
    assert rows and all(row["stage"] == "envelope" for row in rows)
    assert all(row["evidence"]["geometry"] == stage.asset for row in rows)
    assert session.document.guiding_surface.layers[-1].stage == stage
    session.command("undo")
    session.wait()
    rows = session.issues.presentation.query({"provider": "skin.v1"})["records"]
    assert rows and all(row["evidence"]["geometry"] == previous.asset for row in rows)
