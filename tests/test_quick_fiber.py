"""Fiber creation requires a geodesic Curve on the selected guide."""

from pathlib import Path

import pytest

from anthroforge.core.fibers import Fiber
from tests.graph_fixtures import add_graph

CUBE = Path(__file__).resolve().parents[1] / "examples/primitives/cube.obj"


def cube(session):
    target = add_graph(session, "box")
    session.wait()
    return target


def placed(session, target, owner=""):
    session.wait()
    points = [dict(position=[x, 0, .501]) for x in (-.4, .4)]
    source = session.command("curve.create", engine="GEODESIC", owner=owner, points=points)
    session.wait()
    fiber = session.command("fiber.create", curve=source)
    session.command("object.delete", target=source)
    session.wait()
    item = session.document.object(fiber)
    assert isinstance(item, Fiber)
    return item


def test_surface_placement_cannot_create_a_fiber(session):
    with pytest.raises((KeyError, ValueError), match="fiber.place"):
        session.command("fiber.place", points=[])
    assert not session.document.objects


@pytest.mark.parametrize("engine", ["BEZIER", "POLYLINE"])
def test_fiber_rejects_non_geodesic_construction(session, engine):
    source = session.command("curve.create", engine=engine)
    session.wait()
    before = session.document
    with pytest.raises(ValueError, match="geodesic"):
        session.command("fiber.create", curve=source)
    assert session.document == before


def test_ready_geodesic_capture_can_be_undone_without_removing_the_source(session, monkeypatch):
    from tests.test_guide_fiber_workflow import guide_curve

    source = guide_curve(session, monkeypatch)
    original = session.document.object(source)
    key = session.command("fiber.create", curve=source)
    assert isinstance(session.document.object(key), Fiber)
    session.command("undo")
    assert key not in session.document.registry.records
    assert session.document.object(source) == original
    session.command("redo")
    assert session.document.object(key).result.asset
