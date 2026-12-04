"""Multiple physical frames survive persistence and drive actual guide transport."""

import json
from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import (
    guide_attachment_capture,
    guide_attachment_transport,
    guide_attachment_weights,
    guiding_surface,
    skin_assets,
    skin_evaluation,
    skin_jobs,
    storage,
)
from anthroforge.application.skin_draft_build import DraftRequest
from anthroforge.application.skin_results import ComputedStage
from anthroforge.core.construction import Primitive
from anthroforge.native.mesh import NativeCancellation
from tests.test_guide_attachment_transport import model


def two_bones(session):
    original, shell = model(session)
    original.scene.close()
    first = replace(original.document.entities[0], primitive=Primitive('IMPORTED', source='bone'))
    second = replace(first, id="second", parent=first.id)
    document = replace(original.document, entities=(first, second))
    captured = guiding_surface.capture(session.engine, document, session.resources, 0)
    scene = skin_evaluation.prepare_scene(session.engine, captured.geometry, 0)
    request = DraftRequest(
        session.engine, document, session.resources, 0, captured, scene, True, 0.01
    )
    return request, shell, contributors(shell)


def contributors(shell):
    return skin_assets.create(
        dict(face_contributors=np.full((shell.counts[3], 1), 3, np.uint64)),
        dict(construction=dict(enclosures=[dict(entity="owner"), dict(entity="second")])),
    )


def retain(session, request, shell, payload):
    definition = guide_attachment_capture.capture(request, shell, payload)
    output = dict(scp_guide=ComputedStage(shell, payload, attachment=definition))
    stages = skin_jobs.accepted_stages(request.document, output, ())
    skin_jobs.retain_resources(session, output, stages)
    session.document = skin_jobs.merge(request.document, stages)
    request.scene.close()
    return definition


def moved(session, shifts):
    entities = []
    for entity, xyz in zip(session.document.entities, shifts, strict=True):
        matrix = session.engine.transform([*xyz, 0, 0, 0, 1, 1, 1])
        entities.append(replace(entity, matrix=matrix))
    return replace(session.document, entities=tuple(entities))


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_two_source_guide_follows_diagonal_then_reverses(session, monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    request, shell, payload = two_bones(session)
    definition = retain(session, request, shell, payload)
    assert len(definition.arrays["bindings"]) == 2 * shell.counts[0]
    for shifts in ([[0.1, 0, 0], [0, 0.2, 0]], [[0, 0, 0], [0, 0, 0]]):
        output = guide_attachment_transport.evaluate(
            session.engine, moved(session, shifts), session.resources,
            NativeCancellation(session.engine), 0.01,
        )["scp_guide"]
        np.testing.assert_allclose(output.mesh.array(0), shell.array(0) + np.sum(shifts, axis=0))
        np.testing.assert_array_equal(output.mesh.array(3), shell.array(3))
        assert output.attachment is definition


def test_multiple_frames_roundtrip_with_references_and_weights(session, tmp_path):
    request, shell, payload = two_bones(session)
    definition = retain(session, request, shell, payload)
    path = tmp_path / "multiple.anthroforge"
    storage.atomic_save(path, session.document, session.resources)
    document, resources = storage.read_package(path, session.engine)
    loaded = guide_attachment_transport.definition(document, resources)
    assert json.loads(loaded.metadata)["schema"] == 3
    for name in ("point_ids", "targets", "bindings", "references", "weights"):
        np.testing.assert_array_equal(loaded.arrays[name], definition.arrays[name])


def test_schema_one_definition_is_read_without_recapturing():
    arrays = dict(vertices=np.array([[1, 2, 3]]), targets=np.array([7]), bindings=np.ones((1, 28)))
    old = skin_assets.create(arrays, dict(schema=1))
    adapted = guide_attachment_transport.binding_arrays(old)
    np.testing.assert_array_equal(adapted["targets"], [7])
    np.testing.assert_array_equal(adapted["point_ids"], [0])
    np.testing.assert_array_equal(adapted["references"], [[1, 2, 3]])
    np.testing.assert_array_equal(adapted["weights"], [1])
    assert "point_ids" not in old.arrays


def test_capture_weights_ties_and_zero_distance():
    ids = np.array([0, 0, 1, 1, 1, 2, 2])
    weights = guide_attachment_weights.inverse_square(ids, np.array([0., 3, 2, 4, 8, 0, 0]))
    np.testing.assert_array_equal(weights, [1, 0, 1, .25, .0625, 1, 1])


def test_one_unit_weight_frame_on_every_contributing_instance(session):
    request, _, payload = two_bones(session)
    mesh = request.capture.sources[0].mesh
    points = mesh.array(0) + [0.1, 0.15, 0.08]
    shell = session.engine.create_mesh(points, mesh.array(1), mesh.array(2))
    try:
        arrays = guide_attachment_capture.capture(request, shell, payload).arrays
        for target in (0, 1):
            local = arrays["targets"] == target
            np.testing.assert_array_equal(arrays["point_ids"][local], np.arange(len(points)))
            np.testing.assert_array_equal(arrays["weights"][local], np.ones(len(points)))
    finally:
        request.scene.close()
