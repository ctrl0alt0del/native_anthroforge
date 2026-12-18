"""Builder-owned parameter edits and immutable applied configuration selection."""

from dataclasses import replace
from typing import Any

from anthroforge.core.guiding_surface import GuidingSurface
from anthroforge.core.skin_draft import BuilderConfiguration


def policy(builder: str) -> Any:
    from .skin_evaluation import BUILDERS

    if builder not in BUILDERS:
        raise ValueError(f"The selected draft builder {builder} is unavailable.")
    return BUILDERS[builder].settings


def decode(skin: Any, builder: str = "") -> Any:
    record = skin.draft_settings.configuration(builder)
    return policy(record.builder).configuration(record)


def store(skin: Any, builder: str, values: Any) -> Any:
    record = policy(builder).encode(values)
    return replace(skin, draft_settings=skin.draft_settings.updated(record))


def configure(skin: Any, builder: str, values: dict[str, Any]) -> Any:
    selected = policy(builder)
    current = decode(skin, builder)
    return store(skin, builder, selected.configure(current, values))


def contributor(skin: Any, owner: str, values: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    from .skin_evaluation import BUILDERS

    remaining = dict(values)
    for key, builder in BUILDERS.items():
        selected = builder.settings
        changes = {k: remaining.pop(k) for k in selected.contributor_fields if k in remaining}
        if changes:
            current = decode(skin, key)
            skin = store(skin, key, selected.configure_contributor(current, owner, changes))
    return skin, remaining


def settings_for(skin: Any, owner: str, builder: str = "") -> Any:
    selected = policy(builder or skin.draft_settings.backend)
    return selected.contributor(decode(skin, builder), owner)


def effective(skin: Any, owner: str, name: str) -> Any:
    selected = policy(skin.draft_settings.backend)
    config = decode(skin)
    return selected.effective(config, selected.contributor(config, owner), name)


def structure(record):
    from anthroforge.core import skin_avbd_settings

    if record.builder != "AVBD":
        return ()
    batches = skin_avbd_settings.decode(record).batches
    return tuple((b.id, b.members, b.passes, b.groups, b.chains) for b in batches if b.members)


def automatic(skin: GuidingSurface) -> BuilderConfiguration:
    from .skin_builder_registry import BUILDERS

    previous = skin.migration_draft
    if skin.applied_draft is not None:
        previous = skin.applied_draft.configuration
    if previous is not None and previous.builder in BUILDERS:
        return previous
    return skin.draft_settings.configuration()


def for_guide(skin: GuidingSurface) -> BuilderConfiguration:
    applied = automatic(skin)
    selected = skin.draft_settings.configuration()
    if skin.prior_passes is not None or structure(applied) != structure(selected):
        return selected
    return applied


def projected(document: Any, config: BuilderConfiguration) -> Any:
    settings = document.guiding_surface.draft_settings.updated(config)
    guide = replace(document.guiding_surface, draft_settings=replace(settings, backend=config.builder))
    if guide.prior_passes is not None and config != document.guiding_surface.draft_settings.configuration():
        guide = replace(guide, combined_passes=guide.prior_passes, prior_passes=None)
    return document if guide == document.guiding_surface else replace(document, guiding_surface=guide)


def retained(skin: Any) -> set[str]:
    from .skin_evaluation import BUILDERS
    from .skin_field_configuration import resources as legacy_resources

    records = list(skin.draft_settings.configurations)
    records += [skin.applied_draft.configuration] if skin.applied_draft else []
    records += [skin.migration_draft] if skin.migration_draft else []
    current = set().union(
        *(BUILDERS[r.builder].settings.resources(r) for r in records if r.builder in BUILDERS)
    )
    return current.union(*(legacy_resources(r) for r in records if r.builder == "FIELD"))
