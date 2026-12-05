"""Routing and advisory collision queries consume explicit anatomy surface providers."""

import numpy as np
import pytest

from anthroforge.core.results import Port
from anthroforge.core.routing_obstacles import references, targets
from tests.test_automatic_routing import ready
from tests.test_fiber_collision_issues import collisions, scene
from tests.test_fiber_creation import bind, path
from tests.test_skin_jobs import mock_builder
from tests.test_tissue_workflow import assembly, guided_bone


def radial(session):
    bone = guided_bone(session)
    point = session.command("construction.point.create", position=[0, 0, 0.5], guided=True)
    anchor = session.command("anchor.create", source=point)["object_id"]
    tissue = session.command("tissue.create", source=anchor, preset="CUSTOM")
    session.command("tissue.inflation", target=tissue, changes=dict(amount=0.3))
    session.wait()
    assert session.document.object(tissue).final_result.status == "ready"
    return bone, tissue


def line(session, engine="ROUTED"):
    key = session.command(
        "curve.create", engine=engine, points=[dict(position=[x, 0, 0.64]) for x in (-1, 1)]
    )
    return ready(session, key)


def clears_tissue_height(session, curve, tissue):
    asset = session.document.object(tissue).final_result.asset
    top = session.assets[asset].mesh.array(0)[:, 2].max()
    assert path(session, curve)[:, 2].max() >= top


@pytest.mark.routed
def test_automatic_tissue_obstacle_routes_and_exclusion_restores_straight_path(session):
    _, tissue = radial(session)
    item = line(session)
    assert tissue in targets(session.document, item)
    assert any(
        r.target == tissue and r.role == "TISSUE_FINAL" for r in references(session.document, item)
    )
    clears_tissue_height(session, item.id, tissue)
    session.command("curve.engine_settings", curve=item.id, excluded_obstacles=[tissue])
    ready(session, item.id)
    np.testing.assert_allclose(
        path(session, item.id)[:, 1:3], np.tile([0, 0.64], (len(path(session, item.id)), 1)), atol=1e-8
    )


@pytest.mark.routed
def test_manual_tissue_obstacles_follow_final_surface_revisions(session):
    _, tissue = radial(session)
    item = line(session)
    session.command("curve.engine_settings", curve=item.id, obstacles=[tissue])
    item = ready(session, item.id)
    assert targets(session.document, item) == (tissue,)
    assert (
        Port(tissue, "final")
        in session.document.index.structure.dependencies[Port(item.id, "path")]
    )
    session.command("tissue.inflation", target=tissue, changes=dict(amount=0.4))
    changed = ready(session, item.id)
    assert changed.result.revision > item.result.revision
    clears_tissue_height(session, item.id, tissue)


def test_authored_fiber_reports_tissue_contact_without_rerouting(session):
    bone, tissue = radial(session)
    source = line(session, "POLYLINE")
    fiber = bind(session, bone, source.id)
    before = path(session, fiber.id)
    session.command("issues.recheck", provider="fiber_collisions.v1")
    session.wait()
    rows = [r for r in collisions(session) if tissue in r["related"]]
    assert rows and rows[0]["evidence"]["surface_role"] == "TISSUE_FINAL"
    np.testing.assert_array_equal(path(session, fiber.id), before)
    assert session.document.object(fiber.id).engine == "POLYLINE"


@pytest.mark.routed
def test_routed_fiber_remains_available_but_cannot_drive_tissue(session):
    bone, _ = radial(session)
    source = line(session)
    fiber = bind(session, bone, source.id)
    before = session.document
    with pytest.raises(ValueError, match="GEODESIC"):
        session.command("tissue.create", source=fiber.id, preset="CUSTOM")
    assert session.document == before and fiber.engine == "ROUTED"


@pytest.mark.routed
def test_inspection_crop_keeps_routing_obstacle_and_path_current(session):
    _, _, tissue = assembly(session)
    item = line(session)
    session.command(
        "tissue.crop",
        target=tissue,
        changes=dict(enabled=True, origin=[10, 0, 0], normal=[1, 0, 0]),
    )
    changed = ready(session, item.id)
    assert changed.result == item.result
    assert tissue in targets(session.document, changed)
    key = session.document.object(tissue).final_result.asset
    assert session.assets[key].mesh.counts[3] > 0
    session.command("tissue.crop", target=tissue, changes=dict(enabled=False))
    assert ready(session, item.id).result == item.result


def fail_final(monkeypatch, target):
    from anthroforge.application import tissue_evaluation

    original = tissue_evaluation.EVALUATORS["final"]

    def evaluate(engine, document, resources, item, cancel):
        if item.id == target:
            raise ValueError("Injected final surface failure")
        return original(engine, document, resources, item, cancel)

    monkeypatch.setitem(tissue_evaluation.EVALUATORS, "final", evaluate)


def test_failed_surface_keeps_unrelated_collision_evidence(session, monkeypatch):
    mock_builder(monkeypatch)
    bone, _ = scene(session)
    point = session.command("construction.point.create", position=[0, 0, 0.5], guided=True)
    anchor = session.command("anchor.create", source=point)["object_id"]
    tissue = session.command("tissue.create", source=anchor, preset="CUSTOM")
    session.wait()
    fail_final(monkeypatch, tissue)
    session.command("evaluate", entities=[tissue])
    session.wait()
    assert session.document.object(tissue).final_result.status == "failed"
    assert any(bone in row["related"] for row in collisions(session))
    rows = session.command("issues.list", filters=dict(code="COLLISION_SURFACE_UNAVAILABLE"))["records"]
    assert any(row["target"] == tissue for row in rows)
