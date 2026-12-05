"""The new graph is one cancellable writer; history never receives future captured inputs."""

from threading import Event

import pytest

from anthroforge.application import surface_jobs
from anthroforge.core.fibers import Fiber
from tests.test_guide_fiber_workflow import guide_curve
from tests.test_skin_jobs import mock_builder


@pytest.fixture(autouse=True)
def bounded_enclosure(monkeypatch):
    mock_builder(monkeypatch)


def rails(session, monkeypatch):
    curve = guide_curve(session, monkeypatch)
    points = [dict(position=p) for p in ((-.3, .2, 2), (-.2, -.3, 2))]
    second = session.command("curve.create", engine="GEODESIC", points=points)
    session.wait()
    return [session.command("fiber.create", curve=key) for key in (curve, second)]


def blocked(monkeypatch):
    original, entered, release = surface_jobs.compute, Event(), Event()

    def compute(*args):
        entered.set()
        assert release.wait(5)
        return original(*args)

    monkeypatch.setattr(surface_jobs, "compute", compute)
    return entered, release


def start(session, monkeypatch):
    curves = rails(session, monkeypatch)
    before = session.document.objects
    entered, release = blocked(monkeypatch)
    result = session.command("membrane.create", fibers=curves)
    session.scheduler.tick()
    assert entered.wait(5)
    assert session.document.objects == before
    return result, release, before


def test_cancel_discards_entire_graph(session, monkeypatch):
    result, release, before = start(session, monkeypatch)
    session.command("job.cancel", job_id=result["job_id"])
    release.set()
    session.wait()
    assert session.document.objects == before
    assert result["object_id"] not in session.document.registry.records
    session.resources.require(session.document)


def test_undo_running_creation_and_redo_restart(session, monkeypatch):
    result, release, before = start(session, monkeypatch)
    session.command("undo")
    release.set()
    session.wait()
    assert session.document.objects == before
    session.command("redo")
    session.wait()
    assert session.document.object(result["object_id"]).result.asset
    assert not session.scheduler.errors


def test_failure_leaves_no_converted_curves_or_surface(session, monkeypatch):
    def fail(*args):
        raise ValueError("Injected capture failure")

    curves = rails(session, monkeypatch)
    before = session.document.objects
    monkeypatch.setattr(surface_jobs, "compute", fail)
    result = session.command("membrane.create", fibers=curves)
    session.wait()
    assert session.document.objects == before
    assert result["object_id"] not in session.document.registry.records
    assert any("Injected capture failure" in e for e in session.scheduler.errors)


def test_edit_during_capture_restarts_with_current_input(session, monkeypatch):
    curves = rails(session, monkeypatch)
    entered, release = blocked(monkeypatch)
    result = session.command("membrane.create", fibers=curves)
    session.scheduler.tick()
    assert entered.wait(5)
    point = session.document.object(curves[0]).points[1].id
    session.command("curve.point.update", curve=curves[0], point=point, position=[0, 0.3, 0.9])
    release.set()
    session.wait()
    check_restarted_membrane(session, result, curves)


def check_restarted_membrane(session, result, curves):
    item = session.document.object(result["object_id"])
    fiber = session.document.object(item.curves[0].curve)
    assert isinstance(fiber, Fiber) and fiber.id == curves[0]
    assert fiber.points[1].guide == session.document.object(curves[0]).points[1].guide
    assert not session.scheduler.errors
    session.command("undo")
    session.wait()
    session.resources.require(session.document)


def test_ordinary_rail_is_rejected_atomically(session, monkeypatch):
    curve = guide_curve(session, monkeypatch)
    before = session.document.objects
    with pytest.raises(ValueError, match="must be Fibers"):
        session.command("membrane.create", fibers=[curve])
    assert session.document.objects == before
