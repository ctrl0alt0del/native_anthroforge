"""Authored SCP construction settings cross history, storage, inspection and worker capture."""

import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from anthroforge.application import guiding_surface, skin_avbd_capture
from anthroforge.application import skin_builder_configuration as builders
from anthroforge.application.skin_inputs import build_signature
from anthroforge.application.skin_draft_build import DraftRequest
from anthroforge.application.skin_stage_policy import ordered_sources
from anthroforge.core.entities import SCP
from anthroforge.core.skin_avbd_settings import AvbdConfiguration, AvbdContributor, decode
from anthroforge.core.skin_tree import preorder
from anthroforge.core.tissues import TissueVCP


def change(session, owner, **values):
    session.command("skin.contributor.configure", owner=owner, values=values)


def tree_nodes():
    return [
        SCP(i, id=i, parent=p)
        for i, p in (
            ("root", ""),
            ("right", "root"),
            ("left", "root"),
            ("arm", "right"),
            ("digit", "arm"),
            ("tip", "digit"),
        )
    ]


def authored_tree(session):
    rows = (
        AvbdContributor("root", build_mode="FILL"),
        AvbdContributor("arm"),
        AvbdContributor("digit", build_mode="FOLLOW"),
    )
    return replace(
        session.document,
        entities=tuple(tree_nodes()),
        guiding_surface=builders.store(session.document.guiding_surface, "AVBD", AvbdConfiguration(contributors=rows)),
    )


def test_tree_includes_empty_groups_and_nested_modes(session):
    doc = authored_tree(session)
    found = dict(preorder(doc))
    assert list(found) == ["root", "right", "arm", "digit", "tip", "left"]
    assert found["arm"].mode_owner == "root"
    assert found["tip"].mode_owner == "digit"
    assert found["left"].mode == "FILL"
    config = decode(doc.guiding_surface.draft_settings.configuration("AVBD"))
    reduced = builders.store(
        doc.guiding_surface,
        "AVBD",
        replace(config, contributors=tuple(r for r in config.contributors if r.owner != "arm")),
    )
    assert dict(preorder(replace(doc, guiding_surface=reduced)))["tip"] == found["tip"]


def test_tissue_stages_follow_document_order(session):
    doc = authored_tree(session)
    names = ("z-muscle", "a-muscle")
    from tests.test_tissue_contracts import membrane_document

    guide_doc, item = membrane_document()
    snapshot = SimpleNamespace(
        index=doc.index, guiding_surface=doc.guiding_surface,
        objects=[TissueVCP(name=n, id=n, source="surface") for n in names],
        object=lambda key: guide_doc.object(item.source),
    )
    table = {
        key: (SimpleNamespace(owner=key, kind="TISSUE", instance=""),) for key in reversed(names)
    }
    assert ordered_sources(snapshot, table)[1] == list(names)


def test_reparent_changes_policy_signature(session):
    doc = authored_tree(session)
    moved = tuple(replace(e, parent="left") if e.id == "tip" else e for e in doc.entities)
    new = replace(doc, entities=moved)
    assert dict(preorder(new))["tip"].mode == "FILL"
    assert build_signature(doc) != build_signature(new)


def select_avbd(session):
    guide = session.document.guiding_surface
    session.replace_document(
        guiding_surface=replace(guide, draft_settings=replace(guide.draft_settings, backend="AVBD"))
    )


def capture_recipe(session, path):
    doc = session.document
    capture = guiding_surface.capture(session.engine, doc, session.resources, 0)
    req = DraftRequest(session.engine, doc, session.resources, 0, capture, None, skeletal=True)
    skin_avbd_capture.stage(path, req)
    return json.loads((path / "recipe.json").read_text())


def test_retired_limb_settings_leave_state_untouched(session, assembly):
    original = session.document
    with pytest.raises(ValueError, match="retired"):
        change(session, assembly[1], limb={})
    assert session.document == original


def test_explicit_fill_starts_new_region_and_follow_leaves_it(session):
    doc = authored_tree(session)
    extra = AvbdContributor("right", build_mode="FILL")
    config = decode(doc.guiding_surface.draft_settings.configuration("AVBD"))
    skin = builders.store(
        doc.guiding_surface, "AVBD", replace(config, contributors=(*config.contributors, extra))
    )
    policies = dict(preorder(replace(doc, guiding_surface=skin)))
    assert policies["arm"].mode_owner == "right"
    assert policies["digit"].mode == "FOLLOW"
    assert policies["left"].mode_owner == "root"


def test_fill_capture_reports_declaring_and_affected_scp(session, assembly, tmp_path):
    root, child = assembly
    change(session, child, build_mode="FILL")
    with pytest.raises(ValueError, match=f"Fill Region {child} at {child}"):
        capture_recipe(session, tmp_path)
    assert (
        decode(session.document.guiding_surface.draft_settings.configuration("AVBD"))
        .contributors[-1]
        .build_mode
        == "FILL"
    )
