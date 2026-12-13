"""Copy per-bone enclosure authoring and apply the chosen project-wide defaults."""

from dataclasses import asdict, replace
from typing import Any

from anthroforge.core import skin_avbd_settings, guide_batch_copy
from anthroforge.core.skin_draft import configuration

from . import assembly_guide_plan
from .skin_builder_configuration import automatic


def prepare(preparation: Any) -> Any:
    bones = preparation.source.document.index.entities.keys() & preparation.selection.records.keys()
    if not bones:
        return None
    strategy = preparation.options.get("guide_settings")
    if strategy not in ("keep_destination", "apply_source"):
        raise ValueError("Choose Keep destination guide settings or Apply source guide settings.")
    target = preparation.destination.guiding_surface
    source = preparation.source.document.guiding_surface.draft_settings.configuration("AVBD")
    copied = skin_avbd_settings.decode(source)
    pending = merged(target.draft_settings.configuration("AVBD"), copied, preparation, strategy)
    applied = merged(automatic(target), copied, preparation, strategy, pending=False)
    return target.draft_settings.updated(pending), applied, imported_passes(preparation)


def imported_passes(preparation):
    from uuid import NAMESPACE_URL, uuid5

    from anthroforge.core.guide_passes import remap

    source = preparation.source.document.guiding_surface
    ids = preparation.ids
    return remap(source.combined_passes, ids,
                 lambda p: str(uuid5(NAMESPACE_URL, ids[p.parent_id] + "/" + p.id)))


def omissions(preparation):
    record = preparation.source.document.guiding_surface.draft_settings.configuration("AVBD")
    batches = skin_avbd_settings.decode(record).batches
    for batch in guide_batch_copy.incomplete(batches, preparation.ids):
        message = f"Skipped incomplete batch {batch.label}. Copied members use Follow Geometry."
        yield dict(reference=batch.id, message=message, blocking=False)
    for item in preparation.source.document.guiding_surface.combined_passes:
        keys = {item.parent_id, *item.member_ids}
        if keys.intersection(preparation.ids) and keys.difference(preparation.ids):
            message = f"Skipped incomplete combined Qhull pass {item.label}."
            yield dict(reference=item.id, message=message, blocking=False)


def merged(record: Any, source: Any, preparation: Any, strategy: str, pending=True) -> Any:
    ids = preparation.ids
    existing = skin_avbd_settings.decode(record)
    incoming = guide_batch_copy.incoming(source, ids)
    batches = guide_batch_copy.merged(existing, source, ids) if pending else existing.batches
    globals_ = source if strategy == "apply_source" else existing
    plan = assembly_guide_plan.combined(preparation, existing, source, strategy)
    edited = replace(globals_, plan=plan, batches=batches, contributors=(*existing.contributors, *incoming))
    return configuration("AVBD", asdict(edited))


def install(guide: Any, settings: Any) -> Any:
    if settings is None:
        return guide
    pending, active, added = settings
    return replace(guide, draft_settings=pending, applied_draft=None, migration_draft=active,
                   combined_passes=(*guide.combined_passes, *added))
