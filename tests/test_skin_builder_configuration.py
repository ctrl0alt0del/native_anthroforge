"""Pending builder records cannot contaminate another builder's accepted inputs."""

from dataclasses import asdict, replace

import pytest

from anthroforge.application import skin_builder_codec, skin_codec, skin_inputs
from anthroforge.application import skin_builder_configuration as builders
from anthroforge.core.skin import SkinContributor
from anthroforge.core.guiding_surface import GuidingSurface
from anthroforge.application.storage import decode_guiding_surface
from anthroforge.core import skin_field
from anthroforge.core.skin_draft import AppliedDraftConfiguration, DraftSettings, configuration


def select(skin, name):
    return replace(skin, draft_settings=replace(skin.draft_settings, backend=name))


def test_inactive_field_settings_do_not_change_avbd_dependencies(session):
    skin = select(GuidingSurface(), "AVBD")
    initial = replace(session.document, guiding_surface=skin)
    legacy = configuration("FIELD", dict(settings=dict(gap_strength=0.13)))
    changed = replace(skin, draft_settings=skin.draft_settings.updated(legacy))
    current = replace(initial, guiding_surface=changed)
    assert skin_inputs.envelope(initial) == skin_inputs.envelope(current)
    assert skin_inputs.build_signature(initial) == skin_inputs.build_signature(current)
    assert builders.decode(changed).plan == "{}"


def test_inactive_invalid_parameters_are_not_validated_by_another_builder():
    invalid = configuration("FIELD", dict(settings=dict(gap_strength=99)))
    skin = GuidingSurface(draft_settings=DraftSettings("AVBD", (invalid,)))
    assert builders.decode(skin).plan == "{}"
    assert builders.retained(skin) == set()
    with pytest.raises(ValueError):
        builders.decode(skin, "FIELD")


def test_removed_field_builder_cannot_be_selected():
    with pytest.raises(ValueError, match="unavailable"):
        builders.policy("FIELD")


def test_automatic_capture_uses_applied_record_and_preserves_pending_edits(session):
    applied = configuration("AVBD", dict(root_vertices=402))
    skin = GuidingSurface(applied_draft=AppliedDraftConfiguration(applied, 1))
    skin = builders.configure(skin, "AVBD", dict(root_vertices=802))
    doc = replace(session.document, guiding_surface=skin)
    captured = builders.projected(doc, builders.automatic(skin))
    assert builders.decode(captured.guiding_surface).root_vertices == 402
    assert builders.decode(doc.guiding_surface).root_vertices == 802
    assert doc.guiding_surface.draft_settings.backend == "AVBD"


def test_legacy_assets_preserve_unknown_provenance_and_frozen_migration_settings():
    legacy = dict(envelope_settings=dict(gap_strength=0.4), envelope=dict(asset="old"))
    legacy["contributors"] = [dict(owner="bone", collagen=0.3, build_mode="FOLLOW")]
    skin = decode_guiding_surface(dict(skin=legacy))
    assert skin.applied_draft is None and skin_codec.decode(legacy).update_mode == "DRAFT"
    assert (
        skin_field.decode(skin.draft_settings.configuration("FIELD")).contributors[0].collagen
        == 0.3
    )
    assert builders.decode(skin, "AVBD").contributors[0].build_mode == "FOLLOW"
    edited = builders.configure(skin, "AVBD", dict(root_vertices=800))
    assert builders.automatic(edited) == edited.draft_settings.configuration()
    assert edited.migration_draft == skin.migration_draft
    assert decode_guiding_surface(dict(guiding_surface=skin_builder_codec.encode(edited))) == edited


def test_builder_record_serialization_preserves_applied_paint_resource():
    old = configuration("FIELD", dict(contributors=[dict(owner="bone", painted="paint")]))
    current = configuration("FIELD", dict(contributors=[dict(owner="bone", painted="new-paint")]))
    skin = GuidingSurface(
        draft_settings=DraftSettings("AVBD", (current,)),
        applied_draft=AppliedDraftConfiguration(old, 1),
    )
    assert builders.retained(skin) == {"paint", "new-paint"}
    assert decode_guiding_surface(dict(guiding_surface=skin_builder_codec.encode(skin))) == skin
    assert not {"collagen", "gap_strength", "build_mode"} & asdict(SkinContributor("bone")).keys()


def test_unknown_contributor_fields_are_rejected():
    with pytest.raises(TypeError, match="unrecognized"):
        skin_codec.decode(dict(contributors=[dict(owner="bone", unrecognized=1)]))
