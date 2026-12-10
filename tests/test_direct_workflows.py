"""Direct workflows preserve attachment intent, shared deletion policy and one-action undo."""

import pytest

from anthroforge.core.fibers import AttachedCurve
from tests.graph_fixtures import add_graph
from tests.test_fiber_creation import bind, scene


def last_fiber(session):
    session.wait()
    fibers = [item for item in session.document.objects if isinstance(item, AttachedCurve)]
    assert fibers, session.scheduler.errors
    return fibers[-1]


@pytest.mark.parametrize("closed, count", [(False, 2), (True, 1)])
def test_default_capture_is_in_place_and_one_undo(session, closed, count):
    target, source = scene(session, closed)
    original = session.document.object(source)
    before = len(session.history.entries)
    session.command("construction.curve.attach", curve=source)
    fiber = last_fiber(session)
    assert len(fiber.bindings) == count
    assert {b.target for b in fiber.bindings} == {"root"}
    assert fiber.id == source and fiber.points == original.points
    assert len(session.history.entries) == before + 1
    session.navigate(-1)
    assert session.document.object(source) == original
    session.navigate(1)
    session.wait()
    assert session.document.object(fiber.id).bindings == fiber.bindings


def two_surfaces(session):
    root, _ = scene(session)
    other = add_graph(session, "box", parent=root)
    session.wait()
    session.command("scp.transform", entity=other, values=[8, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait()
    source = session.command(
        "curve.create", points=[dict(position=p) for p in [[0.6, 0, 0], [7.4, 0, 0]]]
    )
    session.wait()
    return root, other, source


def test_default_capture_reports_missing_surfaces_without_history_or_objects(session):
    source = session.command("curve.create")
    session.wait()
    before, count = session.document, len(session.history.entries)
    with pytest.raises(ValueError, match="No built guide layer"):
        session.command("construction.curve.attach", curve=source)
    assert session.document == before and len(session.history.entries) == count


def test_delete_impact_distinguishes_leaf_from_parent_without_mutation(session, assembly):
    root, child = assembly
    before, count = session.document, len(session.history.entries)
    leaf = session.command("object.delete.inspect", target=child)
    parent = session.command("object.delete.inspect", target=root)
    assert not leaf["affected"]
    assert child in {row["id"] for row in parent["affected"]}
    assert session.document == before and len(session.history.entries) == count


def test_delete_impact_allows_a_bone_under_a_guide_bound_fiber(session):
    """The fiber binds to the guide layer, which rebuilds without the bone: listed, not refused."""
    target, source = scene(session)
    fiber = bind(session, target, source)
    affected = session.command("object.delete.inspect", target=target)["affected"]
    assert fiber.id in {row["id"] for row in affected}


def test_delete_impact_counts_ordinary_parenting_and_workspace_ownership(session):
    root = session.command("scp.empty", name="Root")
    child = session.command("curve.create", parent=root)
    associated = session.command("curve.create", owner=root)
    session.wait()
    affected = session.command("object.delete.inspect", target=root)["affected"]
    assert {child, associated}.issubset({row["id"] for row in affected})


def first_control(session, entity):
    key = session.document.entity(entity).construction.keys[0].text()
    return dict(kind="GRAPH", target=entity, part=key)


def test_delete_impact_names_shared_control_consumers(session):
    root, other, _ = two_surfaces(session)
    elements = [first_control(session, key) for key in (root, other)]
    hook = session.command("hook.create", elements=elements)
    session.wait()
    plan = session.command("object.delete.inspect", target=hook)
    assert plan["operation"] == "control.delete"
    assert {root, other} <= {row["id"] for row in plan["affected"]}
    session.command(plan["operation"], **plan["arguments"])
    assert hook not in session.document.index.controls
    session.command("undo")
    assert session.document.control(hook).bindings


def test_delete_impact_does_not_allow_referenced_source_deletion(session):
    _, curve = scene(session, closed=True)
    session.command("surface.create", curves=[curve], kind="PATCH")
    session.wait()
    with pytest.raises(ValueError, match="referenc|consumer|source"):
        session.command("object.delete.inspect", target=curve)
