"""Production attachment routes preserve chart orientation, branch isolation and rigid motion."""

import json
from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from anthroforge.core.entities import SCP, Attachment
from anthroforge.core.results import EvaluationResult
from anthroforge.native import (
    attachment_executor,
    attachments,
    construction,
    scp_attachment_adapter,
)
from tests.conftest import CUBE
from tests.test_attachment_frame_parity import captured
from tests.test_boolean_exterior_bindings import thumb_pair


def test_nested_child_emerges_with_same_guide_topology_and_valid_audits(session):
    root = session.command("import", path=str(CUBE), units=1)["entity_id"]
    session.wait()
    child = session.command("import", path=str(CUBE), parent=root, units=0.2)["entity_id"]
    session.wait()
    before = session.document.guiding_surface.layers[0].stage
    session.command("scp.transform", entity=child, values=[1, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait()
    after = session.document.guiding_surface.layers[0].stage
    assert after.attachment == before.attachment and after.asset != before.asset
    for array in (1, 2, 3, 4):
        np.testing.assert_array_equal(session.assets[before.asset].mesh.array(array),
                                      session.assets[after.asset].mesh.array(array))
    audit = json.loads(session.resources.skin[after.data].metadata)["attachment_audit"]
    assert all(audit[key]["valid"] for key in ("bones", "obstacles"))


def test_previous_receipt_requires_rechecking_charted_inputs_only(session):
    from anthroforge.core.attachment_provenance import receipt, required

    parent, child, meshes = chart_case(session, "STABLE_SURFACE")
    current = replace(child, pose_receipt=replace(receipt(child, parent), evaluator_version=1))
    active = {child.id}
    old = [parent, current]
    assert not scp_attachment_adapter.compatible_receipts(old, meshes, active)
    assert required(old, active) == active
    plain = session.engine.create_mesh([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [0, 1, 2], [0, 3])
    plain_meshes = dict.fromkeys(meshes, plain)
    compatible = scp_attachment_adapter.compatible_receipts(old, plain_meshes, active)
    assert compatible == active and not required(old, active, compatible=compatible)


def chart_case(session, strategy):
    reference, _ = thumb_pair(session)
    xyz = reference.array(0).copy()
    xyz[:, 0] += 0.4 * xyz[:, 1]
    xyz[:, 2] *= 1.7
    meshes = {"reference": reference, "edited": construction.deformed(reference, xyz)}
    parent = SCP("parent", asset="reference")
    settings = Attachment(child_mode="OBJECT_ORIGIN", follow_rotation=True, strategy=strategy)
    pose = session.engine.transform([0.05, 0.15, 0.12, 4, 7, 2, 1, 1, 1])
    child = SCP("child", parent=parent.id, matrix=pose, attachment=settings)
    child = attachments.capture(session.engine, child, parent, meshes)
    parent = replace(parent, result=EvaluationResult(asset="edited"))
    return parent, child, meshes


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
@pytest.mark.parametrize("strategy", ["STABLE_SURFACE", "DEFORMATION_FLOW"])
def test_charted_parent_uses_material_frame_after_anisotropic_edit(session, backend, strategy):
    parent, child, meshes = chart_case(session, strategy)
    matrix = session.engine.transform([0.2, 0.5, -0.6, 10, 30, 12, 1.7, -0.8, 1.3])
    entities = [replace(parent, matrix=matrix), child]
    active = {child.id}
    expected = attachments.packed(entities, meshes, active)
    attachments.apply_batch(session.engine, expected, 2, Event())
    graph, errors = scp_attachment_adapter.gather(entities, meshes, active, {})
    matrices, status = attachment_executor.execute(graph, Event(), backend)
    assert not errors and not status.any()
    np.testing.assert_allclose(matrices, expected["matrices"], atol=1e-12, rtol=0)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_invalid_sibling_keeps_pose_and_blocks_only_its_descendants(session, monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    parent, good, meshes = captured(session, "SURFACE_NEAREST", True, "STABLE_SURFACE")
    settings = replace(good.attachment, binding=(99999, *good.attachment.binding[1:]))
    bad = replace(good, id="damaged", attachment=settings)
    leaf = attachments.capture(session.engine, replace(good, id="leaf", parent=bad.id), bad, meshes)
    moved = replace(parent, matrix=session.engine.transform([1, 0, 0, 0, 0, 0, 1, 1, 1]))
    result = attachments.propagate(
        session.engine, [moved, good, bad, leaf], meshes, {good.id, bad.id, leaf.id}, Event()
    )
    assert [row.status for row in result[1:]] == ["ready", "failed", "failed"]
    np.testing.assert_allclose(result[1].matrix[3], good.matrix[3] + 1)
    assert result[2].matrix == bad.matrix and result[3].matrix == leaf.matrix


def test_duplicate_preserves_material_binding_after_reopen(session, assembly, tmp_path):
    parent, child = assembly
    binding = session.document.entity(child).attachment
    duplicate = session.command("scp.duplicate", entity=parent)
    session.wait()
    path = str(tmp_path / "copied.anthroforge")
    session.command("save", path=path, blocked_policy="wait")
    session.command("open", path=path)
    session.wait()
    copied = next(row for row in session.document.entities if row.parent == duplicate)
    assert copied.status == "ready" and copied.attachment.binding == binding.binding
    assert copied.attachment.material_domain != binding.material_domain
