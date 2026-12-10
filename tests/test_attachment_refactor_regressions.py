"""Production attachment routes preserve chart orientation, branch isolation and rigid motion."""

import json
from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from anthroforge.native import attachments
from tests.graph_fixtures import add_graph
from tests.test_attachment_frame_parity import captured


def test_nested_child_emerges_with_same_guide_topology_and_valid_audits(session):
    root = add_graph(session, "box")
    child = add_graph(session, "small_box", parent=root)
    before = session.document.guiding_surface.layers[0].stage
    # The box's half extent along x is 1.25, so the child at x = 2 lies wholly outside it.
    session.command("scp.transform", entity=child, values=[2, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait()
    after = session.document.guiding_surface.layers[0].stage
    assert after.attachment == before.attachment and after.asset != before.asset
    for array in (1, 2, 3, 4):
        np.testing.assert_array_equal(session.assets[before.asset].mesh.array(array),
                                      session.assets[after.asset].mesh.array(array))
    audit = json.loads(session.resources.skin[after.data].metadata)["attachment_audit"]
    assert all(audit[key]["valid"] for key in ("bones", "obstacles"))


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_invalid_sibling_keeps_pose_and_blocks_only_its_descendants(session, monkeypatch, backend):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", backend)
    parent, good = captured(session)
    bad = replace(good, id="damaged")
    leaf = attachments.capture(session.engine, replace(good, id="leaf", parent=bad.id), bad)
    moved = replace(parent, matrix=session.engine.transform([1, 0, 0, 0, 0, 0, 1, 1, 1]))
    failures = lambda active: ({}, {bad.id: "Joint control left the graph."})  # noqa: E731
    entities, active = [moved, good, bad, leaf], {good.id, bad.id, leaf.id}
    result = attachments.propagate(session.engine, entities, {}, active, Event(), None, failures)
    assert [row.status for row in result[1:]] == ["ready", "failed", "failed"]
    np.testing.assert_allclose(result[1].matrix[3], good.matrix[3] + 1)
    assert result[2].matrix == bad.matrix and result[3].matrix == leaf.matrix


def test_duplicate_preserves_the_joint_after_reopen(session, assembly, tmp_path):
    parent, child = assembly
    original = session.document.entity(child)
    binding = original.attachment
    duplicate = session.command("scp.duplicate", entity=parent)
    session.wait()
    path = str(tmp_path / "copied.anthroforge")
    session.command("save", path=path, blocked_policy="wait")
    session.command("open", path=path)
    session.wait()
    copied = next(row for row in session.document.entities if row.parent == duplicate)
    assert copied.status == "ready" and copied.attachment.binding == binding.binding
    assert copied.joint == original.joint  # Graph pairs bind controls, not a surface domain.
