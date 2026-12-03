"""The worker capture reuses accepted physical geometry and explicit source policies."""

from dataclasses import replace

import numpy as np

from anthroforge.application import skin_capture, skin_inputs
from anthroforge.application.construction_policy import revisions
from anthroforge.core.skin_draft import configuration
from tests.test_tissue_workflow import assembly


def test_capture_uses_final_tissues_and_records_stable_source_assets(session):
    bone, _membrane, tissue = assembly(session)
    result = skin_capture.capture(session.engine, session.document, session.resources)
    assert {row.identity.owner for row in result.sources} == {bone, tissue}
    assert all(row.asset for row in result.sources)
    assert result.collagen is None
    assert set(result.geometry.owners) == {0, 1}
    assert result.warnings == ()


def test_capture_and_revisions_ignore_workspace_changes(session):
    bone, _membrane, _tissue = assembly(session)
    original = session.document
    inputs = skin_inputs.envelope(original)
    changed = replace(original, workspaces=(replace(original.workspaces[0], hidden=(bone,)),))
    assert revisions(original, inputs) == revisions(changed, inputs)
    first = skin_capture.capture(session.engine, original, session.resources)
    second = skin_capture.capture(session.engine, changed, session.resources)
    np.testing.assert_array_equal(first.geometry.vertices, second.geometry.vertices)
    session.command("skin.configure", section="draft_settings", values={"root_vertices": 802})
    assert revisions(original, inputs) != revisions(session.document, inputs)


def test_legacy_paint_is_not_used_as_avbd_material(session):
    bone, _membrane, _tissue = assembly(session)
    values = dict(owner=bone, collagen_mode="PAINTED", collagen=0.25, painted="old-paint")
    record = configuration("FIELD", dict(contributors=[values]))
    guide = session.document.guiding_surface
    settings = guide.draft_settings.updated(record)
    document = replace(session.document, guiding_surface=replace(guide, draft_settings=settings))
    result = skin_capture.capture(session.engine, document, session.resources)
    assert result.collagen is None and result.warnings == ()
