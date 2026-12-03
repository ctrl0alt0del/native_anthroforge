"""AVBD replaces FIELD without losing legacy geometry or exposing rejected materials."""

import pytest

from anthroforge.application import skin_builder_configuration as builders
from anthroforge.application.storage import decode_guiding_surface
from anthroforge.application.skin_builder_registry import BUILDERS


def test_avbd_is_the_only_default_builder():
    skin = decode_guiding_surface({})
    assert skin.draft_settings.backend == "AVBD"
    assert set(BUILDERS) == {"AVBD"}
    assert builders.decode(skin).root_vertices == 402


def test_removed_selection_migrates_without_relabeling_accepted_result():
    applied = dict(configuration=dict(builder="FIELD", parameters={}), builder_version=1)
    skin = decode_guiding_surface(dict(skin=dict(draft_settings=dict(backend="FIELD"), applied_draft=applied)))
    assert skin.draft_settings.backend == "AVBD"
    assert skin.applied_draft.configuration.builder == "FIELD"
    assert builders.automatic(skin).builder == "AVBD"


def test_rejected_material_is_not_authorable(session):
    before = session.document
    with pytest.raises(ValueError, match="Unknown AVBD"):
        session.command(
            "skin.configure", section="draft_settings", values=dict(model="DIRECTIONAL_FAIRING")
        )
    assert session.document == before
