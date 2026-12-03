"""Construction strategy follows source capabilities across UI, authoring and capture."""

from dataclasses import replace

import pytest

from anthroforge.application import skin_avbd_configuration, skin_avbd_identity, skin_pipeline
from anthroforge.application.storage import read_package
from anthroforge.core.results import Port
from anthroforge.core.skin_source_policy import profile
from tests.test_scp_skin_policy import capture_recipe, change
from tests.test_tissue_routing import radial
from tests.test_tissue_workflow import assembly as surface_assembly


def test_point_source_displaces_the_outer_guide_without_entering_skeletal_capture(session, tmp_path):
    bone, tissue = radial(session)
    inputs = skin_avbd_configuration.inputs(session.document)
    assert Port(tissue, "final") in inputs and Port(tissue, "base") not in inputs
    recipe = capture_recipe(session, tmp_path)
    assert [row["id"] for row in recipe["bones"]] == [bone]
    assert recipe["muscles"] == []
    assert profile(session.document, session.document.object(tissue)).phase == "DISPLACEMENT"


def test_point_default_does_not_inherit_anchor_bone_settings(session):
    bone, tissue = radial(session)
    change(session, bone, build_mode="FILL")
    report = session.command("skin.contributor.inspect", owner=tissue)
    assert report["draft"]["mode"] == "FOLLOW"
    assert report["draft"]["mode_source"] == report["draft"]["limb_source"] == ""
    assert not report["draft"]["choices"] and not report["draft"]["configurable"]
    assert report["draft"]["phase"] == "DISPLACEMENT"


def test_point_cannot_override_skeletal_fill_policy(session, tmp_path):
    _, tissue = radial(session)
    before = session.document
    for setting in ("FOLLOW", "FILL"):
        with pytest.raises(ValueError, match="requires an SCP"):
            change(session, tissue, build_mode=setting)
    assert session.document == before
    path = tmp_path / "point.anthroforge"
    session.command("save", path=str(path), blocked_policy="checkpoint")
    loaded, _ = read_package(path, session.engine)
    assert loaded.guiding_surface.draft_settings == before.guiding_surface.draft_settings


def test_surface_tissue_still_uses_displacement_and_requires_correspondence(session, tmp_path):
    _, _, tissue = surface_assembly(session)
    doc = session.document
    assert profile(doc, doc.object(tissue)).phase == "DISPLACEMENT"
    assert Port(tissue, "base") in skin_avbd_configuration.inputs(doc)
    with pytest.raises(ValueError, match="requires an SCP"):
        change(session, tissue, build_mode="FOLLOW")
    recipe = capture_recipe(session, tmp_path)
    assert recipe["muscles"] == []
    assert all(r["id"] != tissue for r in recipe["bones"])


def test_point_limb_and_topology_budget_rejected_without_mutating_document(session):
    _, tissue = radial(session)
    before = session.document
    for values in (dict(limb={}), dict(target_quads=100)):
        with pytest.raises(ValueError):
            change(session, tissue, **values)
        assert session.document == before


def test_point_final_revision_changes_automatic_pipeline_identity(session):
    _, tissue = radial(session)
    before = session.document
    item = before.object(tissue)
    changed = replace(item, final_result=replace(item.final_result, revision=999))
    objects = tuple(changed if obj.id == tissue else obj for obj in before.objects)
    after = replace(before, objects=objects)
    assert skin_pipeline.anatomy_key(before) != skin_pipeline.anatomy_key(after)


def test_point_edit_leaves_the_complete_skeletal_prefix_unchanged(session, tmp_path):
    _, tissue = radial(session)
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()
    capture_recipe(session, first)
    session.command("tissue.inflation", target=tissue, changes=dict(amount=0.4))
    session.wait()
    capture_recipe(session, second)
    a, b = [skin_avbd_identity.prefixes(p, "runtime") for p in (first, second)]
    assert a == b and len(a[0]) == 1 and not a[1]


def test_point_mirrors_keep_tissue_identity_and_distinct_instances(session, tmp_path):
    bone, tissue = radial(session)
    session.command("mirror.configure", target=bone, enabled=True, shift=2)
    session.wait()
    recipe = capture_recipe(session, tmp_path)
    from anthroforge.core import skin_sources

    assert not any(r["source"]["owner"] == tissue for r in recipe["bones"])
    sides = {r.instance for r in skin_sources.contributors(session.document) if r.owner == tissue}
    assert sides == {"", bone}


def test_point_displacement_preserves_skeletal_attachment_order(session, tmp_path):
    bone, tissue = radial(session)
    from tests.conftest import CUBE

    child = session.command("import", path=str(CUBE), units=0.2, parent=bone)["entity_id"]
    session.wait()
    session.command("scp.transform", entity=child, values=[1, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait()
    change(session, child, limb={})
    rows = capture_recipe(session, tmp_path)["bones"]
    assert [r["id"] for r in rows] == [bone, child]
    assert [r["route"] for r in rows] == ["follow", "limb"]


def test_developer_plan_cannot_use_a_point_tissue_as_root(session, tmp_path):
    bone, tissue = radial(session)
    plan = dict(bones=[dict(id=tissue), dict(id=bone)])
    session.command("skin.configure", section="draft_settings", values=dict(plan=plan))
    with pytest.raises(ValueError, match="source mismatch"):
        capture_recipe(session, tmp_path)
