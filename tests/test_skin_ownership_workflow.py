"""Skin attribution follows construction bindings rather than display or parenting."""

from dataclasses import replace

import numpy as np

from anthroforge.application import skin_capture, skin_density, skin_ownership
import pytest

from anthroforge.core.entities import SCP
from anthroforge.core.mirroring import MirrorRule
from anthroforge.core.skin_sources import Source
from tests.test_tissue_workflow import assembly


def test_tissue_density_uses_guide_contributors_without_mutating_sources(session):
    bone, membrane, tissue = assembly(session)
    before = session.document
    capture = skin_capture.capture(session.engine, before, session.resources)
    mesh = session.assets[before.object(tissue).result.asset].mesh
    result = skin_density.evaluate(before, capture, mesh)
    assert not result.warnings, result.warnings
    np.testing.assert_array_equal(result.ownership.owners, result.plan.owners.index(bone))
    assert session.document is before
    assert skin_ownership.supports(before, Source(tissue, "TISSUE"), set()) == {Source(bone, "SCP")}
    assert before.object(membrane).curves


def mirrored(document):
    bone = document.entities[0]
    root = SCP("Root", id="root")
    entities = (root, replace(bone, parent=root.id))
    return replace(document, entities=entities, mirror_rules=(MirrorRule(root.id, enabled=True),))


def test_mirrored_tissue_supports_use_physical_contributors_and_central_scp(session):
    bone, membrane, tissue = assembly(session)
    document = mirrored(session.document)
    source = Source(tissue, "TISSUE", "root")
    assert skin_ownership.supports(document, source, set()) == {Source(bone, "SCP", "root")}
    central = replace(session.document, mirror_rules=(MirrorRule(bone, enabled=True),))
    assert skin_ownership.supports(central, Source(tissue, "TISSUE", bone), set()) == {Source(bone, "SCP")}


def test_tissue_final_attachment_cannot_supply_a_new_guided_vcp_base(session):
    bone, _, tissue = assembly(session)
    point = session.command("construction.point.create", position=[0, 0, 0.1])
    attached = dict(source=point, parent=tissue, role="TISSUE_FINAL")
    anchor = session.command("construction.point.attach", **attached)["object_id"]
    session.wait()
    before = session.document
    with pytest.raises(ValueError, match="guided point"):
        session.command("tissue.create", source=anchor)
    assert session.document == before


def test_proximity_density_corrects_the_budget_after_tissue_adjustment(session):
    _, _, tissue = assembly(session)
    session.command(
        "skin.configure", section="topology_settings", values={"refinement": "MUSCLE_PROXIMITY"}
    )
    before = session.document
    captured = skin_capture.capture(session.engine, before, session.resources)
    mesh = session.assets[before.object(tissue).result.asset].mesh
    field = skin_density.evaluate(before, captured, mesh)
    assert field.adaptive and field.refinement["tissue_vertices"] > 0
    assert not field.warnings
    expected = before.skin.topology_settings.target_quads
    np.testing.assert_allclose(np.sum(field.density.areas / field.density.lengths**2), expected)
    assert session.document is before
