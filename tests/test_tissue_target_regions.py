"""Target-relative regions preserve source ownership and retained material attachment goals."""

from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from anthroforge.application.resources import referenced
from tests.test_tissue_fiber_material import second_side
from tests.test_tissue_routing import radial
from tests.test_tissue_workflow import roundtrip


def region_scene(session):
    """A tissue whose goal region targets the root guide layer (spec 8: never an SCP)."""
    bone, tissue = radial(session)
    region = session.command("tissue.constraint.add", target=tissue, mask="ALL")
    session.wait()
    return tissue, region, "root"


def bind_region(session, tissue, region, parent, role=""):
    job = session.command(
        "tissue.constraint.bind", target=tissue, constraint=region, parent=parent, role=role
    )
    session.wait()
    row = next(j for j in session.scheduler.jobs if j.id == job)
    assert row.state == "succeeded", row.error
    item = session.document.object(tissue)
    assert item.intrinsic_result.status == "ready", item.intrinsic_result.error
    return next(r for r in item.constraints if r.id == region)


def positions(session, tissue):
    item = session.document.object(tissue)
    assert item.intrinsic_result.status == "ready", item.intrinsic_result.error
    return session.assets[item.intrinsic_result.asset].mesh.array(0).copy()


def material_frame_and_rest(session, tissue):
    item = session.document.object(tissue)
    frame = np.array(item.base_state.frame).reshape(4, 4)
    return frame, session.assets[item.rest_result.asset].mesh.array(0).copy()


def assert_small_support_change(before, after):
    old_frame, old_rest = before
    frame, rest = after
    assert old_frame[:3, 0] @ frame[:3, 0] > 0.99
    assert np.linalg.norm(rest - old_rest, axis=1).max() < 0.01


def test_goal_refuses_an_scp_target(session):
    tissue, region, _ = region_scene(session)
    bone, before = session.document.entities[0].id, session.document
    with pytest.raises(ValueError, match="SCP surfaces are read-only"):
        session.command("tissue.constraint.bind", target=tissue, constraint=region, parent=bone)
    assert session.document == before


def test_goal_follows_a_remeshed_guide_layer(session, monkeypatch):
    from tests.test_guide_bindings import coarse
    from tests.test_skin_jobs import mock_builder

    tissue, region, layer = region_scene(session)
    binding, opening = bind_region(session, tissue, region, layer), positions(session, tissue)
    assert (binding.reference.target, binding.reference.role) == (layer, "GUIDE_LAYER")
    mock_builder(monkeypatch, coarse)
    session.command("guide.layer.build", layer=layer)
    session.wait()
    stage = session.document.guiding_surface.layers[0].stage
    old, new = (session.assets[k].mesh.counts for k in (binding.material_asset, stage.asset))
    assert old != new and binding in session.document.object(tissue).constraints
    np.testing.assert_allclose(positions(session, tissue), opening, atol=0.05)


def landmark(anchor):
    return anchor.id, anchor.guide.corners, anchor.guide.weights, anchor.guide.position


def saved_binding(session, tissue, binding, location):
    keys = referenced(session.document)
    assert binding.binding_asset in keys["bindings"] and binding.material_asset in keys["meshes"]
    roundtrip(session, location / "target-region.anthroforge")
    assert binding in session.document.object(tissue).constraints
    assert session.resources.bindings[binding.binding_asset].bytes > 0


def test_saved_legacy_point_refreshes_rest_once_on_open(session, tmp_path):
    from anthroforge.application.tissue_results import install

    tissue, _, _ = region_scene(session)
    original = session.document.object(tissue)
    legacy = replace(original.base_state, material_direction_version=0)
    install(session, replace(original, base_state=legacy))
    roundtrip(session, tmp_path / "legacy.anthroforge")
    session.wait()
    updated = session.document.object(tissue)
    assert updated.base_state.material_direction_version == 1
    assert updated.rest_result.revision > original.rest_result.revision
    roundtrip(session, tmp_path / "current.anthroforge")
    session.wait()
    assert session.document.object(tissue).rest_result == updated.rest_result


def test_target_motion_updates_only_intrinsic_and_preserves_sources(session):
    _, receiver = radial(session)
    point = session.command("construction.point.create", position=[0.3, 0, 0.5])
    target = session.command("tissue.create", source=point, preset="CUSTOM")
    region = session.command("tissue.constraint.add", target=receiver, mask="ALL")
    session.wait()
    bind_region(session, receiver, region, target, "TISSUE_FINAL")
    original = session.document.object(receiver)
    before = positions(session, receiver)
    session.command("tissue.inflation", target=target, changes=dict(amount=0.22))
    session.wait()
    assert session.document.object(receiver).rest_result == original.rest_result
    assert not np.allclose(positions(session, receiver), before)


def test_binding_undo_redo_and_explicit_unlink_restore_source_goals(session):
    tissue, region, parent = region_scene(session)
    binding = bind_region(session, tissue, region, parent)
    session.navigate(-1)
    assert session.document.object(tissue).constraints[0].reference is None
    session.navigate(1)
    session.wait()
    assert session.document.object(tissue).constraints[0].reference == binding.reference
    session.command("tissue.constraint.unlink", target=tissue, constraint=region)
    session.wait()
    assert session.document.object(tissue).constraints[0].reference is None
    reject_implicit_rebind(session, tissue, region, parent)


def reject_implicit_rebind(session, tissue, region, parent):
    with pytest.raises(ValueError, match="explicit rebind"):
        session.command(
            "tissue.constraint.update",
            target=tissue,
            constraint=region,
            changes=dict(reference=parent),
        )


def test_incompatible_rest_domain_fails_without_implicit_rebind(session):
    tissue, region, parent = region_scene(session)
    binding = bind_region(session, tissue, region, parent)
    before = session.document.object(tissue).intrinsic_result.asset
    session.command("tissue.configure", target=tissue, changes=dict(resolution=12))
    session.wait()
    item = session.document.object(tissue)
    assert item.intrinsic_result.status == "failed" and "rebind" in item.intrinsic_result.error
    assert item.intrinsic_result.asset == before and binding in item.constraints
    rebound = bind_region(session, tissue, region, parent)
    assert rebound.topology != binding.topology and rebound.binding_asset != binding.binding_asset


def held_capture(monkeypatch):
    from anthroforge.application import tissue_region_goals

    entered, release = Event(), Event()
    original = tissue_region_goals.capture

    def capture(*args):
        entered.set()
        assert release.wait(5)
        return original(*args)

    monkeypatch.setattr(tissue_region_goals, "capture", capture)
    return entered, release


def test_undo_cancels_capture_and_redo_restarts_one_authored_binding(session, monkeypatch):
    tissue, region, parent = region_scene(session)
    entered, release = held_capture(monkeypatch)
    session.command("tissue.constraint.bind", target=tissue, constraint=region, parent=parent)
    session.scheduler.tick()
    try:
        assert entered.wait(2)
        session.navigate(-1)
    finally:
        release.set()
    session.wait()
    assert session.document.object(tissue).constraints[0].reference is None
    session.navigate(1)
    session.wait()
    assert session.document.object(tissue).constraints[0].reference.target == parent


def test_constraint_target_material_survives_tissue_compaction(session):
    parent, position = second_side(session)
    point = session.command("construction.point.create", position=position.tolist(), guided=True)
    source = session.command("anchor.create", source=point)["object_id"]
    tissue = session.command("tissue.create", source=source, preset="CUSTOM")
    session.wait()
    region = session.command("tissue.constraint.add", target=tissue, mask="ALL")
    session.wait()
    binding = bind_region(session, tissue, region, parent, "TISSUE_FINAL")
    before = positions(session, tissue)
    session.command("tissue.inflation", target=parent, side="a", changes=dict(enabled=False))
    session.wait()
    np.testing.assert_allclose(positions(session, tissue), before, atol=1e-9)
    assert binding in session.document.object(tissue).constraints


def captured_normals(session, binding, target):

    records = session.resources.bindings[binding.binding_asset].records
    local = session.assets[binding.material_asset].mesh.array(0)[records[:, :3].astype(int)]
    frame = np.eye(4)  # A guide layer's surface is in world space.
    corners = local @ frame[:3, :3].T
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    return normals / np.linalg.norm(normals, axis=1, keepdims=True)


def test_target_offset_uses_captured_surface_normal(session):
    tissue, region, parent = region_scene(session)
    binding = bind_region(session, tissue, region, parent)
    before = positions(session, tissue)
    session.command(
        "tissue.constraint.update", target=tissue, constraint=region, changes=dict(offset=0.1)
    )
    session.wait()
    delta = positions(session, tissue) - before
    np.testing.assert_allclose(np.linalg.norm(delta, axis=1), 0.1, atol=1e-10)
    np.testing.assert_allclose(delta, 0.1 * captured_normals(session, binding, parent), atol=1e-10)


def test_region_binding_memory_has_document_and_history_owners(session, tmp_path):
    from anthroforge.profiling.resource_inventory import inventory
    from tests.test_profile_diagnostics import report

    tissue, region, parent = region_scene(session)
    binding = bind_region(session, tissue, region, parent)
    size = session.resources.bindings[binding.binding_asset].bytes
    session.command("profile.start", memory_mib=16)
    evidence = inventory(session.profiler, session.profiler.resources.owners())
    owners = evidence["by_kind"]["attachments"]["owners"]
    assert owners["document"]["bytes"] >= size and owners["history"]["bytes"] >= size
    data = report(session, tmp_path / "region-memory.afprofile.zip")
    assert data["manifest.json"]["complete"], data["manifest.json"]["losses"]
