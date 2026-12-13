"""Durable guide definitions, retained indexing, real audit and reversible transport."""

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from anthroforge.application import (
    guide_attachment_audit,
    guide_attachment_capture,
    guide_attachment_transport,
    guiding_surface,
    skin_assets,
    skin_evaluation,
    skin_jobs,
    storage,
)
from anthroforge.application.assets import Asset
from anthroforge.application.skin_draft_build import DraftRequest
from anthroforge.application.skin_results import ComputedStage
from anthroforge.core.entities import SCP
from anthroforge.core.results import EvaluationResult
from anthroforge.native.mesh import NativeCancellation


def model(session):
    mesh = session.engine.import_mesh(Path("examples/primitives/cube.obj"), 1, False)
    session.assets["bone"] = Asset(mesh, "fixture", "", 1, False)
    owner = SCP("bone", id="owner", result=EvaluationResult(asset="bone"))
    document = replace(session.document, entities=(owner,))
    capture = guiding_surface.capture(session.engine, document, session.resources, 0)
    scene = skin_evaluation.prepare_scene(session.engine, capture.geometry, 0)
    request = DraftRequest(
        session.engine, document, session.resources, 0, capture, scene, True, 0.01
    )
    shell = session.engine.create_mesh(mesh.array(0) * 3, mesh.array(1), mesh.array(2))
    return request, shell


@pytest.fixture
def retained(session):
    request, shell = model(session)
    arrays = dict(face_contributors=np.ones((shell.counts[3], 1), dtype=np.uint64))
    metadata = dict(construction=dict(enclosures=[dict(entity="owner")]))
    payload = skin_assets.create(arrays, metadata)
    definition = guide_attachment_capture.capture(request, shell, payload)
    output = dict(scp_guide=ComputedStage(shell, payload, attachment=definition))
    stages = skin_jobs.accepted_stages(request.document, output, ())
    skin_jobs.retain_resources(session, output, stages)
    session.document = skin_jobs.merge(request.document, stages)
    request.scene.close()
    return shell, definition


def translated(session, shift):
    source = session.document.entity("owner")
    matrix = session.engine.transform([shift, 0, 0, 0, 0, 0, 1, 1, 1])
    return replace(session.document, entities=(replace(source, matrix=matrix),))


def test_publish_valid_endpoint_when_straight_interpolation_collapses(session, retained):
    shell, definition = retained
    points = shell.array(0) * [-1, -1, 1]
    rotated = session.engine.create_mesh(points, shell.array(1), shell.array(2))
    key = session.document.guiding_surface.layers[0].stage.asset
    session.assets[key] = replace(session.assets[key], mesh=rotated)
    result = guide_attachment_transport.evaluate(
        session.engine, session.document, session.resources, NativeCancellation(session.engine), 0.01
    )["scp_guide"]
    np.testing.assert_allclose(result.mesh.array(0), shell.array(0), atol=1e-12)
    assert result.attachment is definition


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_transport_keeps_indices_and_returns_without_drift(session, retained, monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    shell, definition = retained
    cancel = NativeCancellation(session.engine)
    for shift in (0.0, 0.1, -0.2, 0.1, 0.0):
        outputs = guide_attachment_transport.evaluate(
            session.engine, translated(session, shift), session.resources, cancel, 0.01
        )
        result = outputs["scp_guide"]
        np.testing.assert_allclose(result.mesh.array(0), shell.array(0) + [shift, 0, 0], atol=1e-12)
        for index in (1, 2, 3, 4):
            np.testing.assert_array_equal(result.mesh.array(index), shell.array(index))
        assert result.attachment is definition


def test_schema13_roundtrip_keeps_definition_outside_checkpoints(session, retained, tmp_path):
    _, definition = retained
    path = tmp_path / "bindings.anthroforge"
    storage.atomic_save(path, session.document, session.resources)
    document, resources = storage.read_package(path, session.engine)
    assert document.guiding_surface.layers[0].stage.attachment == definition.digest
    np.testing.assert_array_equal(
        resources.skin[definition.digest].arrays["bindings"], definition.arrays["bindings"]
    )


def test_legacy_guide_requires_explicit_build_without_synthesizing_bindings(session, retained):
    root = session.document.guiding_surface.layers[0]
    stage = replace(root.stage, attachment="")
    doc = replace(
        session.document,
        guiding_surface=session.document.guiding_surface.published({"scp_guide": stage}),
    )
    assert guide_attachment_transport.operation(doc, session.resources) == "transport"
    with pytest.raises(ValueError, match="explicitly"):
        guide_attachment_transport.definition(doc, session.resources)
    assert doc.guiding_surface.layers[0].stage.asset == root.stage.asset


def replaced_source(session, asset):
    source = session.document.entity("owner")
    session.assets["replacement"] = asset
    source = replace(source, result=EvaluationResult(asset="replacement"))
    return replace(session.document, entities=(source,))


def test_same_topology_replacement_keeps_guide_domain(session, retained):
    """The domain names the parent, not its source asset (AF-45)."""
    shell, definition = retained
    doc = replaced_source(session, session.assets["bone"])
    result = guide_attachment_transport.evaluate(
        session.engine, doc, session.resources, NativeCancellation(session.engine), 0.01
    )["scp_guide"]
    np.testing.assert_allclose(result.mesh.array(0), shell.array(0), atol=1e-12)
    assert result.attachment is definition


def test_domain_change_rejects_without_touching_accepted_guide(session, retained):
    shell, _ = retained
    mesh = session.assets["bone"].mesh
    corners, offsets = mesh.array(1).copy(), mesh.array(2)
    corners[offsets[0] : offsets[1]] = np.roll(corners[offsets[0] : offsets[1]], 1)
    changed = session.engine.create_mesh(mesh.array(0), corners, offsets)
    doc = replaced_source(session, replace(session.assets["bone"], mesh=changed))
    with pytest.raises(ValueError, match="domain changed"):
        guide_attachment_transport.evaluate(
            session.engine, doc, session.resources, NativeCancellation(session.engine), 0.01
        )
    assert session.assets[session.document.guiding_surface.layers[0].stage.asset].mesh is shell


def updated_source(session, document, minimum):
    outputs = guide_attachment_transport.evaluate(
        session.engine, document, session.resources, NativeCancellation(session.engine), minimum
    )
    stages = skin_jobs.accepted_stages(document, outputs, ())
    skin_jobs.retain_resources(session, outputs, stages)
    session.document = skin_jobs.merge(document, stages)
    return outputs["scp_guide"].data


def check_contact_snapshot(data, minimum):
    raw, physical = np.split(data.arrays["contact_latest"], 2)
    np.testing.assert_allclose(np.ptp(raw, axis=0), [1, 1, 0.5])
    np.testing.assert_allclose(np.ptp(physical, axis=0), [1, 1, max(minimum, 0.5)])
    assert json.loads(data.metadata)["scp_minimum_thickness"] == minimum


def test_replacement_and_thickness_refresh_both_contact_surfaces_after_reload(session, retained, tmp_path):
    _, definition = retained
    asset = session.assets["bone"]
    mesh = asset.mesh
    points = mesh.array(0) * [1, 1, 0.5]
    changed = session.engine.create_mesh(points, mesh.array(1), mesh.array(2))
    doc = replaced_source(session, replace(asset, mesh=changed))
    check_contact_snapshot(updated_source(session, doc, 0.75), 0.75)
    path = tmp_path / "contacts.anthroforge"
    storage.atomic_save(path, session.document, session.resources)
    session.document, session.resources = storage.read_package(path, session.engine)
    check_contact_snapshot(updated_source(session, session.document, 0.01), 0.01)
    assert session.document.guiding_surface.layers[0].stage.attachment == definition.digest
    np.testing.assert_allclose(np.ptp(definition.arrays["contact_points"], axis=0), 1)


def test_skeletal_audit_rejects_intersection_and_keeps_accepted_asset(session, retained):
    shell, _ = retained
    request, _ = model(session)
    inside = session.engine.create_mesh(shell.array(0) * 0.1, shell.array(1), shell.array(2))
    try:
        with pytest.raises(ValueError, match="failed bones validation"):
            guide_attachment_audit.run(request, inside)
    finally:
        request.scene.close()
    assert session.assets[session.document.guiding_surface.layers[0].stage.asset].mesh is shell


def test_unused_control_vertices_are_not_physical_surface_constraints():
    points = np.array([[100, 100, 100], [0, 0, 0], [1, 0, 0], [0, 1, 0]])
    vertices, faces, start = guide_attachment_audit.surface_record(
        points, np.array([[8, 9, 10]]), 7
    )
    np.testing.assert_array_equal(vertices, points[1:])
    np.testing.assert_array_equal(faces, [[0, 1, 2]])
    assert start == 0


def test_support_candidates_union_incident_faces_and_keep_physical_instances(session):
    mesh = session.engine.import_mesh(Path("examples/primitives/cube.obj"), 1, False)
    masks = np.full((mesh.counts[3], 1), 1, dtype=np.uint64)
    masks[0, 0] = 2
    data = skin_assets.create(dict(face_contributors=masks), {})
    vertices = guide_attachment_capture.masks(mesh, data)
    for vertex in mesh.array(3)[0]:
        assert int(vertices[vertex, 0]) == 3
    assert guide_attachment_capture.candidates([3], ["bone:mirror", "bone"]) == [
        "bone",
        "bone:mirror",
    ]


def duplicate_support_payload(shell):
    return skin_assets.create(
        dict(face_contributors=np.full((shell.counts[3], 1), 3, dtype=np.uint64)),
        dict(construction=dict(enclosures=[dict(entity="z"), dict(entity="a")])),
    )


def test_identical_physical_supports_choose_first_in_stable_order(session):
    request, shell = model(session)
    row = request.capture.sources[0]
    payload = duplicate_support_payload(shell)
    try:
        arrays = guide_attachment_capture.records(
            request, shell, payload, dict(a=SimpleNamespace(mesh=row.mesh, frame=row.frame), z=row)
        )
        np.testing.assert_array_equal(arrays["targets"], np.zeros(shell.counts[0]))
        np.testing.assert_array_equal(arrays["point_ids"], np.arange(shell.counts[0]))
    finally:
        request.scene.close()
