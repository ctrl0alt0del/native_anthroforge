"""Reviewed recapture uses old support frames, then normal attachment propagation."""

from dataclasses import replace
from uuid import uuid4

import numpy as np
import pytest

from anthroforge.application.assets import Asset
from anthroforge.application.storage import write_package
from tests.test_fiber_creation import path as fiber_path
from tests.test_fiber_junctions import assert_ready, bindings, connected
from tests.test_skeleton_update_commands import prepare, replacement
from tests.test_skeleton_update_controls import apply


def tetrahedron(tmp_path):
    path = tmp_path / "tetra.obj"
    path.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 0 1\nf 1 3 2\nf 1 2 4\nf 2 3 4\nf 3 1 4\n")
    return path


def different_topology(session, bone, path):
    item = session.document.entity(bone)
    resource = session.engine.import_mesh(tetrahedron(path), 1, False)
    key, resources = str(uuid4()), session.resources.snapshot()
    resources.meshes[key] = Asset(resource, "test", "", 1, False)
    updated = replace(item, primitive=replace(item.primitive, source=key))
    updated = replace(updated, result=replace(item.result, asset=key))
    values = tuple(updated if e.id == bone else e for e in session.document.entities)
    source = path / "changed.anthroforge"
    write_package(source, replace(session.document, entities=values), resources)
    return source


def test_shared_fiber_correction_uses_junction_source(session, tmp_path):
    bone, _, first, follower, _ = connected(session)
    item = session.document.object(follower)
    pin = item.bindings[0]
    goal = dict(position=[1.8, 0.1, 0.7], target=pin.target, role=pin.role, instance=pin.instance)
    goals = {follower: {pin.point: goal}}
    state = prepare(session, replacement(session, bone, tmp_path), {bone: bone}, placements=goals)
    assert state["ready"], state
    apply(session, state)
    assert_ready(session, first, follower)
    bindings(session, first, follower)
    np.testing.assert_allclose(fiber_path(session, first)[0, :3], goal["position"], atol=1e-8)


def test_correction_cannot_silently_change_target_role(session, tmp_path):
    bone, _, _, follower, _ = connected(session)
    pin = session.document.object(follower).bindings[0]
    goal = dict(position=[1.8, 0.1, 0.7], target=pin.target, role="BASE", instance=pin.instance)
    with pytest.raises(AssertionError, match="targets or roles"):
        prepare(
            session,
            replacement(session, bone, tmp_path),
            {bone: bone},
            placements={follower: {pin.point: goal}},
        )
