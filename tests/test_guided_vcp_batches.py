import json
from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import outer_guide
from anthroforge.core.skin import SkinStage
from tests.graph_fixtures import add_graph
from tests.guided_synthetic import tissues

pytestmark = pytest.mark.usefixtures("dense_box_guide")


def test_two_sided_tissue_guide_finishes_at_numerical_clearance(session):
    from tests.test_tissue_workflow import assembly

    _, _, tissue = assembly(session)
    session.command("tissue.configure", target=tissue, changes=dict(both_sides=True))
    session.command("tissue.inflation", target=tissue, side="b", changes=dict(amount=0.08))
    session.wait()
    assert not session.scheduler.errors
    stage = session.document.guiding_surface.layers[1].stage
    receipt = json.loads(session.resources.skin[stage.data].metadata)["audit"]
    result, = receipt["tissues"].values()
    verify_clearance(session, receipt, result)


def verify_clearance(session, receipt, result):
    counts = ("outside", "crossing_faces", "self", "within_clearance_faces")
    assert receipt["bones"]["valid"] and all(result[k] == 0 for k in counts)
    _, frame = outer_guide.skeleton(session.engine, session.document, session.resources, 0)
    np.testing.assert_allclose(result["required"], frame[3] * 1e-5)
    assert result["required"] <= result["min_distance"] < 2 * (result["required"] + 60e-6)


def meshes(session):
    rows = session.document.guiding_surface.layers
    assert all(row["current"] for row in session.command("guide.inspect")["checkpoints"])
    return [session.assets[row.stage.asset].mesh.array(0).copy() for row in rows]


def apply_edits(session, low, high, sequential):
    for target, amount in [(low, .045), (high, .034)]:
        session.command("tissue.inflation", target=target, changes=dict(amount=amount))
        if sequential:
            session.wait()


def clean_equivalence(session, expected):
    doc = session.document
    for row, mesh in zip(doc.guiding_surface.layers[1:], expected[1:], strict=True):
        guide = doc.guiding_surface.published({row.output: SkinStage()})
        clean = outer_guide.evaluate(session.engine, replace(doc, guiding_surface=guide), session.resources, 0, row.id)
        np.testing.assert_array_equal(mesh, clean.mesh.array(0))


def peers(session):
    from tests.test_guide_layer_lifecycle import point_tissue

    add_graph(session, "box")
    selected = session.document.guiding_surface.active
    low = point_tissue(session, "lower", selected, -.25)
    high = point_tissue(session, "upper", selected, .3)
    return low, high


def test_batched_peers_equal_sequential_and_clean_result(session):
    low, high = peers(session)
    original = meshes(session)
    revisions = [r.stage.revision for r in session.document.guiding_surface.layers]
    session.begin()
    apply_edits(session, low, high, False)
    session.commit()
    session.wait()
    expected = meshes(session)
    rows = session.document.guiding_surface.layers
    assert [r.stage.revision - old for r, old in zip(rows, revisions, strict=True)] == [0, 1]
    clean_equivalence(session, expected)
    replay_edits(session, original, expected, low, high)


def replay_edits(session, original, expected, low, high):
    session.command("undo")
    session.wait()
    np.testing.assert_array_equal(meshes(session), original)
    apply_edits(session, low, high, True)
    np.testing.assert_array_equal(meshes(session), expected)


def test_shipped_layered_muscles_use_independent_material_bodies(session):
    from anthroforge.core.guide_support import support
    records = tissues(session, stop="rimpath")
    lower, upper = (session.document.object(records[k]) for k in ("tissue1", "tissue2"))
    layers = session.document.guiding_surface.layers
    assert [support(session.document, tissue) for tissue in (lower, upper)] == [r.id for r in layers[:2]]
    assert all(tissue.final_result.status == "ready" for tissue in (lower, upper))
    meshes(session)


def prepare_final(session):
    add_graph(session, "box")
    session.wait()
    topology = dict(target_quads=1000, symmetry="NONE", backend="INSTANT")
    session.command("skin.configure", section="topology_settings", values=topology)
    session.command("skin.configure", section="deformation_settings", values=dict(proxy_resolution=12))
    session.command("skin.update_mode", mode="FINAL")
    session.wait()


def add_point_muscles(session):
    session.begin()
    for position in ([0.17, 0.25, 2], [-0.23, -0.19, 2]):
        point = session.command("construction.point.create", guided=True, position=position)
        anchor = session.command("anchor.create", source=point)["object_id"]
        session.command("tissue.create", source=anchor, preset="CLOSED_BULK")
    session.command("tick")
    session.commit()
    session.wait()


def test_final_mode_batch_deforms_existing_topology_once(session):
    prepare_final(session)
    before = session.document
    previous = session.assets[before.skin.final.asset].mesh
    start = len(session.scheduler.jobs)
    add_point_muscles(session)
    after = session.document
    jobs = [(j.kind, j.state) for j in session.scheduler.jobs[start:] if j.kind.startswith("skin_")]
    assert jobs == [("skin_envelope", "succeeded"), ("skin_deformation", "succeeded")]
    assert after.guiding_surface.layers[0] == before.guiding_surface.layers[0]
    assert after.guiding_surface.layers[-1].stage.revision == 1
    assert (after.skin.topology, after.skin.reference) == (before.skin.topology, before.skin.reference)
    final = session.assets[after.skin.final.asset].mesh
    np.testing.assert_array_equal(final.array(3), previous.array(3))
    assert np.max(np.abs(final.array(0) - previous.array(0))) > 1.e-6
