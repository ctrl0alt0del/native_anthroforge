"""Conversions and copied anatomical assemblies retain explicit internal junctions."""

import pytest

from tests.test_curve_conversion import preview
from tests.test_curve_conversion import source as curve
from tests.test_junction_workflow import reference


def test_sampled_conversion_preserves_interior_junction_identity(session):
    a, b = curve(session), curve(session)
    ref = reference(session, a, 1)
    joint = session.command("junction.create", source=ref, targets=[reference(session, b)])
    session.wait()
    token = preview(session, a, samples=13)
    session.command("curve.conversion.accept", token=token)
    session.wait()
    item = session.document.object(a)
    point = next(p for p in item.points if p.id == ref["point"])
    assert point.junction == joint and len(item.points) == 13
    assert session.document.object(b).result.status == "ready"


@pytest.mark.routed
def test_routing_conversion_requires_shared_constraints(session):
    a, b = curve(session), curve(session)
    session.command(
        "junction.create", source=reference(session, a, 1), targets=[reference(session, b)]
    )
    session.wait()
    item = session.document.object(a)
    routing_preview(session, item)
    session.wait()
    status = session.command("curve.conversion.status")
    assert status["state"] == "failed" and "junction point" in status["error"]


def routing_preview(session, item):
    session.command(
        "curve.conversion.preview",
        curve=item.id,
        engine="ROUTED",
        mode="AUTHORED",
        points=[item.points[0].id, item.points[-1].id],
    )
