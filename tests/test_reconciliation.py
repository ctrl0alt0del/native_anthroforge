"""One reconciler decides which dependents follow a changed parent (AF-45)."""

from dataclasses import replace

import pytest

from anthroforge.application import reconciliation
from anthroforge.application.reconciliation import Trigger
from anthroforge.core.entities import SCP


def scene(session):
    parent = SCP("parent", id="parent", parent="root")
    child = SCP("child", id="child", parent="parent")
    return replace(session.document, entities=(parent, child, SCP("root", id="root")))


def test_matching_replacement_only_replaces_the_source():
    assert reconciliation.replaced(True) == {Trigger.SOURCE_REPLACED}
    assert reconciliation.replaced(False) == {
        Trigger.SOURCE_REPLACED,
        Trigger.SURFACE_TOPOLOGY_CHANGED,
    }


def test_child_scps_follow_any_parent_change_without_review(session):
    """A child SCP follows by graph joint or parent origin (0.5.2): it is no dependent."""
    document = scene(session)
    assert reconciliation.dependents(document, "parent") == ()
    assert reconciliation.dependents(document, "root") == ()
    assert reconciliation.assess(document, "parent", reconciliation.replaced(False)) == ()


def test_unregistered_records_are_never_dependents_and_cannot_be_recaptured(session):
    document = scene(session)
    unrelated = object()
    assert reconciliation.parents(unrelated) == frozenset()
    assert reconciliation.references(unrelated) == {}
    context = reconciliation.Recapture(session.engine, document, document, session.resources, 0)
    with pytest.raises(ValueError, match="Unsupported"):
        reconciliation.rebound(context, unrelated, "parent")
