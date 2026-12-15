"""Single contributing frames survive persistence and drive actual guide transport."""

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
from anthroforge.core.entities import SCP
from anthroforge.core.mirroring import MirrorRule
from anthroforge.native.mesh import NativeCancellation
from tests.test_guide_attachment_transport import model, updated_source


def two_bones(session):
    original, shell = model(session)
    original.scene.close()
    first = replace(original.document.entities[0], primitive=Primitive('GRAPH', source='bone'))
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
def test_two_source_guide_follows_selected_owner_then_reverses(session, monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    request, shell, payload = two_bones(session)
    definition = retain(session, request, shell, payload)
    assert len(definition.arrays["bindings"]) == shell.counts[0]
    for shifts in ([[0.1, 0, 0], [0, 0.2, 0]], [[0, 0, 0], [0, 0, 0]]):
        output = guide_attachment_transport.evaluate(
            session.engine, moved(session, shifts), session.resources,
            NativeCancellation(session.engine), 0.01,
        )["scp_guide"]
        np.testing.assert_allclose(output.mesh.array(0), shell.array(0) + shifts[0])
        np.testing.assert_array_equal(output.mesh.array(3), shell.array(3))
        assert output.attachment is definition


def test_single_frames_roundtrip_with_contact_reference(session, tmp_path):
    request, shell, payload = two_bones(session)
    definition = retain(session, request, shell, payload)
    path = tmp_path / "multiple.anthroforgex"
    storage.atomic_save(path, session.document, session.resources)
    document, resources = storage.read_package(path, session.engine)
    loaded = guide_attachment_transport.definition(document, resources)
    assert json.loads(loaded.metadata)["schema"] == 4
    for name in ("point_ids", "targets", "bindings", "references", "weights",
                 "contact_points", "contact_faces", "contact_ranges"):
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


def legacy_stage(session, minimum=0.01):
    request, shell, payload = two_bones(session)
    metadata = json.loads(payload.metadata) | skin_evaluation.metadata(request.capture)
    metadata["scp_minimum_thickness"] = minimum
    arrays = dict(payload.arrays) | skin_evaluation.binding_data({}, request.capture)
    retain(session, request, shell, skin_assets.create(arrays, metadata))
    guide = session.document.guiding_surface
    stage = guide.layers[0].stage
    fresh = session.resources.skin[stage.attachment]
    old_arrays = {k: v for k, v in fresh.arrays.items() if not k.startswith("contact_")}
    old = skin_assets.create(old_arrays, json.loads(fresh.metadata) | dict(schema=3))
    session.resources.skin[old.digest] = old
    guide = guide.published({"scp_guide": replace(stage, attachment=old.digest)})
    session.document = replace(session.document, guiding_surface=guide)
    return shell, old


def test_legacy_upgrade_captures_pre_edit_geometry_and_guide(session):
    shell, old = legacy_stage(session)
    shifted = moved(session, [[.125, 0, 0], [0, .25, 0]])
    result = guide_attachment_transport.evaluate(
        session.engine, shifted, session.resources, NativeCancellation(session.engine), .01
    )["scp_guide"]
    assert result.attachment.digest != old.digest
    assert json.loads(result.attachment.metadata)["schema"] == 4
    np.testing.assert_array_equal(result.attachment.arrays["vertices"], shell.array(0))
    np.testing.assert_allclose(result.mesh.array(0), shell.array(0) + [.125, 0, 0])


def test_capture_weights_ties_and_zero_distance():
    ids = np.array([0, 0, 1, 1, 1, 2, 2])
    weights = guide_attachment_weights.inverse_square(ids, np.array([0., 3, 2, 4, 8, 0, 0]))
    np.testing.assert_array_equal(weights, [1, 0, 1, .25, .0625, 1, 1])


def test_upgrade_keeps_accepted_thickness_separate_from_pending_edit(session):
    legacy_stage(session, 1.25)
    cancel = NativeCancellation(session.engine)
    result = guide_attachment_transport.evaluate(
        session.engine, session.document, session.resources, cancel, 0.01
    )["scp_guide"]
    baseline = result.attachment.arrays["contact_points"]
    latest = result.data.arrays["contact_latest"]
    assert np.ptp(baseline, axis=0).max() == pytest.approx(1.25)
    np.testing.assert_allclose(np.ptp(latest, axis=0), 1.0)


def mirrored_bone(session):
    request, shell = model(session)
    parent = SCP("parent", id="parent")
    child = replace(request.document.entities[0], parent=parent.id)
    rule = MirrorRule(parent.id, enabled=True, shift=0.1)
    doc = replace(request.document, entities=(parent, child), mirror_rules=(rule,))
    capture = guiding_surface.capture(session.engine, doc, session.resources, 0)
    request = replace(request, document=doc, capture=capture)
    masks = np.ones((shell.counts[3], 1), np.uint64)
    metadata = dict(construction=dict(enclosures=[dict(entity=child.id)]))
    payload = skin_assets.create(dict(face_contributors=masks), metadata)
    return retain(session, request, shell, payload)


def test_unbound_mirror_updates_collision_and_removal_requires_rebuild(session):
    definition = mirrored_bone(session)
    for shift in (0.2, 0.1, 0.2):
        rule = replace(session.document.mirror_rules[0], shift=shift)
        doc = replace(session.document, mirror_rules=(rule,))
        assert guide_attachment_transport.operation(doc, session.resources) == "transport"
        data = updated_source(session, doc, 0.01)
        centers = data.arrays["contact_latest"].reshape(4, 8, 3).mean(axis=1)
        np.testing.assert_allclose(centers[:2, 0], 2 * shift)
        np.testing.assert_allclose(centers[2:], 0, atol=1e-12)
        assert session.document.guiding_surface.layers[0].stage.attachment == definition.digest
    removed = replace(doc, mirror_rules=())
    assert guide_attachment_transport.operation(removed, session.resources) == "build"


def test_one_unit_weight_frame_per_guide_vertex(session):
    request, _, payload = two_bones(session)
    mesh = request.capture.sources[0].mesh
    points = mesh.array(0) + [0.1, 0.15, 0.08]
    shell = session.engine.create_mesh(points, mesh.array(1), mesh.array(2))
    try:
        arrays = guide_attachment_capture.capture(request, shell, payload).arrays
        np.testing.assert_array_equal(arrays["point_ids"], np.arange(len(points)))
        np.testing.assert_array_equal(arrays["weights"], np.ones(len(points)))
    finally:
        request.scene.close()
