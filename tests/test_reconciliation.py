"""One reconciler decides which dependents follow a changed parent (AF-45)."""

from dataclasses import replace

import pytest

from anthroforge.application import reconciliation
from anthroforge.application.reconciliation import Trigger
from anthroforge.core.entities import SCP, Attachment
from anthroforge.core.replacement_reviews import Change

SURFACE = Attachment()
ORIGIN = Attachment(parent_mode="OBJECT_ORIGIN")


def scene(session):
    parent = SCP("parent", id="parent", parent="root", attachment=ORIGIN)
    on_surface = SCP("surface child", id="surface", parent="parent", attachment=SURFACE)
    on_origin = SCP("origin child", id="origin", parent="parent", attachment=ORIGIN)
    root = SCP("root", id="root")
    entities = (parent, on_surface, on_origin, root)
    return replace(session.document, entities=entities)


def test_matching_replacement_only_replaces_the_source():
    assert reconciliation.replaced(True) == {Trigger.SOURCE_REPLACED}
    assert reconciliation.replaced(False) == {
        Trigger.SOURCE_REPLACED,
        Trigger.SURFACE_TOPOLOGY_CHANGED,
    }


def test_dependents_are_found_through_their_strategies(session):
    document = scene(session)
    assert {item.id for item in reconciliation.dependents(document, "parent")} == {
        "surface",
        "origin",
    }
    assert [item.id for item in reconciliation.dependents(document, "root")] == ["parent"]
    assert reconciliation.dependents(document, "origin") == ()


def test_surface_children_follow_matching_topology_and_origin_children_always(session):
    document = scene(session)
    child, origin = document.entity("surface"), document.entity("origin")
    assert reconciliation.follows(child, reconciliation.replaced(True))
    assert not reconciliation.follows(child, reconciliation.replaced(False))
    assert reconciliation.follows(origin, reconciliation.replaced(False))


def test_changed_topology_lists_only_dependents_that_cannot_follow(session):
    document = scene(session)
    assert reconciliation.assess(document, "parent", reconciliation.replaced(True)) == ()
    rows = reconciliation.assess(document, "parent", reconciliation.replaced(False))
    description = "Recapture this child SCP's attachment while preserving its current pose."
    assert rows == (Change("rebind:surface", "surface", "REBIND", description),)


def test_unregistered_records_are_never_dependents_and_cannot_be_recaptured(session):
    document = scene(session)
    unrelated = object()
    assert reconciliation.parents(unrelated) == frozenset()
    assert reconciliation.references(unrelated) == {}
    context = reconciliation.Recapture(session.engine, document, document, session.resources, 0)
    with pytest.raises(ValueError, match="Unsupported"):
        reconciliation.rebound(context, unrelated, "parent")


def test_child_scp_rejects_placement_corrections(session):
    document = scene(session)
    context = reconciliation.Recapture(session.engine, document, document, session.resources, 0)
    with pytest.raises(ValueError, match="surface-placement correction"):
        reconciliation.placed(context, document.entity("surface"), "parent", {})
