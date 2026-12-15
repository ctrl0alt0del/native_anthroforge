"""Public authoring, persistence and capture ownership."""

from unittest.mock import patch

import numpy as np
import pytest

from anthroforge.application import fiber_trace, geodesic_evaluation, storage
from tests.test_skin_jobs import build, imported


def guide_curve(session, monkeypatch):
    imported(session, monkeypatch)
    build(session)
    points = [dict(position=p) for p in ((0.1, 0.3, 2.5), (0.4, -0.3, 2.5))]
    source = session.command("curve.create", engine="GEODESIC", points=points)
    session.wait()
    return source


def test_public_fiber_copy_and_storage(session, monkeypatch, tmp_path):
    source = guide_curve(session, monkeypatch)
    fiber = session.command("fiber.create", curve=source)
    item = session.document.object(fiber)
    assert {p.id for p in item.points}.isdisjoint(p.id for p in session.document.object(source).points)
    with pytest.raises(ValueError, match="Anchor, Fiber or Membrane"):
        session.command("tissue.create", source=source)
    vcp = session.command("tissue.create", source=fiber)
    session.wait()
    assert session.document.object(vcp).final_result.asset, session.document.object(vcp).base_result
    file = tmp_path / "fiber.anthroforgex"
    session.command("save", path=str(file), blocked_policy="wait")
    doc, resources = storage.read_package(file, session.engine)
    assert resources.paths[doc.object(fiber).result.asset].capture is not None


def test_guided_point_defines_anchor(session, monkeypatch):
    imported(session, monkeypatch)
    build(session)
    point = session.command("construction.point.create", guided=True, position=[.2, .3, 2.5])
    anchor = session.command("anchor.create", source=point)["object_id"]
    vcp = session.command("tissue.create", source=anchor, preset="CLOSED_BULK")
    session.wait()
    assert session.document.object(vcp).final_result.asset
    assert session.document.object(anchor).source == point
    with pytest.raises(ValueError, match="not on a guide yet"):
        session.command("construction.point.guide", target=point)


def test_place_on_guide_snaps_a_free_point_with_one_undo(session, monkeypatch):
    imported(session, monkeypatch)
    build(session)
    point = session.command("construction.point.create", position=[0.2, 0.3, 2.5])
    session.command("construction.point.guide", target=point)
    item = session.document.object(point)
    assert item.guide.layer == session.document.guiding_surface.active
    np.testing.assert_allclose(item.position, item.guide.position, atol=1e-9)
    session.command("undo")
    assert session.document.object(point).guide is None


def test_branch_clearance_and_position_edits(session, monkeypatch):
    source = guide_curve(session, monkeypatch)
    fiber = session.command("fiber.create", curve=source)
    shared = session.document.object(fiber).points[0]
    branch = session.command("curve.branch.create", source=dict(curve=fiber, point=shared.id),
                             points=[dict(position=shared.position), dict(position=[-.3, .2, 1])])
    session.wait()
    endpoint = session.document.object(branch).points[0]
    session.command("curve.point.update", curve=branch, point=endpoint.id, clearance=.004)
    session.wait()
    np.testing.assert_allclose(path(session, fiber)[0], path(session, branch)[0], atol=1e-10)
    assert session.document.object(fiber).points[0].clearance == .004
    session.command("curve.point.update", curve=fiber, point=shared.id, position=[.17, .2, 2])
    session.wait()
    np.testing.assert_allclose(path(session, fiber)[0], path(session, branch)[0], atol=1e-10)


def path(session, key):
    item = session.document.object(key)
    assert item.result.status == "ready", item.result.error
    return session.resources.paths[item.result.asset].path.array()[:, :3]


def test_selected_rails_create_one_named_membrane_and_vcp(session, monkeypatch):
    a = guide_curve(session, monkeypatch)
    points = [dict(position=p) for p in ((-.4, .3, 2), (-.1, -.3, 2))]
    b = session.command("curve.create", engine="GEODESIC", points=points)
    session.wait()
    rails = [session.command("fiber.create", curve=key) for key in (a, b)]
    value = session.command("tissue.create", fibers=rails, name="Sheet")
    session.wait()
    job = session.scheduler.registry.by_id[value["job_id"]]
    assert job.state == "succeeded", job.error
    membrane = session.document.object(value["membrane"])
    assert [use.curve for use in membrane.curves] == rails
    vcp = session.document.object(value["object_id"])
    assert vcp.source == membrane.id and vcp.final_result.asset, vcp.base_result


def test_clearance_only_reuses_capture_and_author_edit_recaptures(session, monkeypatch):
    source = guide_curve(session, monkeypatch)
    fiber = session.command("fiber.create", curve=source)
    point = session.document.object(fiber).points[0].id
    with patch.object(geodesic_evaluation, "evaluate", wraps=geodesic_evaluation.evaluate) as solve:
        session.command("curve.point.update", curve=fiber, point=point, clearance=.003)
        session.wait()
        assert solve.call_count == 0
        session.command("curve.point.update", curve=fiber, point=point, position=[.3,.1,2])
        session.wait()
        assert solve.call_count == 1
    assert session.document.object(fiber).result.status == "ready"


def test_source_point_edit_propagates_to_anchor_and_vcp(session, monkeypatch):
    imported(session, monkeypatch)
    build(session)
    point = session.command("construction.point.create", guided=True, position=[.1, .1, 2])
    anchor = session.command("anchor.create", source=point)["object_id"]
    vcp = session.command("tissue.create", source=anchor)
    session.wait()
    previous = session.document.object(vcp).final_result.asset
    session.command("construction.point.update", target=point, position=[-.2, .2, 2])
    session.wait()
    hit = session.document.object(point).guide
    np.testing.assert_allclose(session.document.object(anchor).resolved_position, hit.position)
    assert session.document.object(vcp).final_result.asset != previous


def test_guide_rebuild_replaces_an_existing_fiber_capture(session, monkeypatch):
    curve = guide_curve(session, monkeypatch)
    fiber = session.command("fiber.create", curve=curve)
    original = session.resources.paths[session.document.object(fiber).result.asset].capture
    with patch.object(fiber_trace, "capture", wraps=fiber_trace.capture) as capture:
        session.command("guide.checkpoint.build",
            checkpoint=session.document.guiding_surface.layers[0].id)
        session.wait()
    current = session.document.object(fiber)
    assert current.result.status == "ready", current.result.error
    new = session.resources.paths[current.result.asset].capture
    assert capture.call_count == 1 and new.generation != original.generation
