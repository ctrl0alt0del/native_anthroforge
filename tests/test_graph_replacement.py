"""Graph edits that reshape a bone (specification_052 Q15, plan C8): an edit that keeps the
surface or breaks nothing applies directly, and one that would break surface dependents is
assessed, approved and installed as one undoable change, without a lock."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import graph_editing
from anthroforge.application import graph_scp_file as codec
from tests.graph_fixtures import add_graph


@pytest.fixture
def bound(session):
    """A box bone with a catalogue region on its surface: since 0.5.2 curves, goals and hooks
    follow through the guide or by joint, so regions are what a new topology leaves behind."""
    bone = add_graph(session, "box", label="Bone")
    region = session.command("catalogue.region.set", target=bone, name="Patch", triangles=[0, 1])
    session.wait()
    return bone, region


def region_available(session, region):
    return session.command("catalogue.region.inspect", region=region)["available"]


def assessed(session, bone, **arguments):
    result = session.command("graph.replace.assess", entity=bone, **arguments)
    session.wait(10)
    state = session.command("graph.replace.status")
    assert state["state"] == "ready", (state, [j.error for j in session.scheduler.jobs if j.error])
    return result["token"], state


def approve(session, token, state):
    keys = [row["key"] for row in state["changes"]]
    result = session.command("graph.replace.apply", token=token, approved=keys)
    session.wait(10)
    return result


def prepared(session, bone):
    """The editor document of a Prepare-stage change to the bone, which then holds it."""
    document = graph_editing.open_state(session, bone)[1].document
    changed = replace(document.preparation, target=document.preparation.target + 1)
    return codec.encode(replace(document, preparation=changed))


def faces(session, bone):
    return session.document.entity(bone).construction.faces


def test_a_reshaping_edit_that_breaks_a_dependent_must_be_assessed(session, bound):
    bone, _ = bound
    with pytest.raises(ValueError, match="assess it for approval first"):
        session.command("graph.update", entity=bone, faces=faces(session, bone) + 200)


def test_an_edit_that_keeps_the_surface_or_breaks_nothing_is_unchanged(session, bound):
    bone, _ = bound
    threshold = session.document.entity(bone).construction.threshold
    result = session.command("graph.replace.assess", entity=bone, threshold=threshold * 1.1)
    assert result["state"] == "unchanged"
    alone = add_graph(session, "capsule", parent=bone)  # Jointed: nothing binds its surface.
    result = session.command(
        "graph.replace.assess", entity=alone, faces=faces(session, alone) + 200
    )
    assert result["state"] == "unchanged"


def test_an_approved_surface_edit_lists_the_region_to_redefine(session, bound):
    bone, curve = bound
    before = faces(session, bone)
    token, state = assessed(session, bone, faces=before + 200)
    assert not state["matching_correspondence"]
    assert [(row["target"], row["action"]) for row in state["changes"]] == [(curve, "REDEFINE")]
    with pytest.raises(ValueError, match="Explicitly approve"):
        session.command("graph.replace.apply", token=token)
    result = approve(session, token, state)
    assert result["dropped"] == [] and result["rejoined"] == []
    assert faces(session, bone) == before + 200 and not region_available(session, curve)
    session.command("undo")
    assert faces(session, bone) == before and region_available(session, curve)


def test_a_prepare_change_is_assessed_with_a_new_asset(session, bound):
    bone, curve = bound
    source = session.document.entity(bone).primitive.source
    data = prepared(session, bone)
    with pytest.raises(ValueError, match="assess it for approval first"):
        session.command("graph.apply", entity=bone, data=data)
    token, state = assessed(session, bone, data=data)
    approve(session, token, state)
    assert session.document.entity(bone).primitive.source != source
    session.command("undo")
    assert session.document.entity(bone).primitive.source == source


def test_an_approved_rebuild_rejoins_the_joints_touching_the_bone(session, bound):
    bone, _ = bound
    jointed = add_graph(session, "capsule", parent=bone, label="Jointed")
    matrix = session.document.entity(jointed).matrix
    token, state = assessed(session, bone, data=prepared(session, bone))
    result = approve(session, token, state)
    assert result["rejoined"] == ["Jointed rejoins at the closest nodes after Bone's rebuild."]
    item = session.document.entity(jointed)
    assert item.status == "ready" and not item.joint.manual
    np.testing.assert_allclose(item.matrix, matrix, atol=1e-9)


def test_a_rebuild_lists_the_manual_joint_picks_it_clears_for_approval(session):
    """Codex review: a picked joint is cleared by a Prepare rebuild only once approved."""
    bone = add_graph(session, "box", label="Bone")
    child = add_graph(session, "capsule", parent=bone, label="Child")
    other = session.document.entity(bone).construction.keys[-1].text()
    session.command("joint.pick", entity=child, parent=other)
    session.wait(10)
    data = prepared(session, bone)
    with pytest.raises(ValueError, match="assess it for approval first"):
        session.command("graph.apply", entity=bone, data=data)
    token, state = assessed(session, bone, data=data)
    assert [(row["target"], row["action"]) for row in state["changes"]] == [(child, "JOINT_PICK")]
    approve(session, token, state)
    assert not session.document.entity(child).joint.manual
