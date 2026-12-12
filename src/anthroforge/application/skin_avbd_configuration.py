"""AVBD-only route, input and configuration policies."""

import json
from dataclasses import replace
from typing import Any

from anthroforge.core import (
    anatomical_surfaces,
    skin_avbd_settings,
    skin_source_policy,
    skin_sources,
)
from anthroforge.core.skin_limb import SkinLimb
from anthroforge.core.surface_references import SurfaceReference

FIELDS = frozenset(skin_avbd_settings.AvbdContributor.__dataclass_fields__) - {"owner"}


def configure(config: Any, values: dict[str, Any]) -> Any:
    values = dict(values)
    unknown = set(values) - set(skin_avbd_settings.AvbdConfiguration.__dataclass_fields__)
    if unknown:
        raise ValueError("Unknown AVBD settings: " + ", ".join(sorted(unknown)))
    if isinstance(values.get("plan"), dict):
        values["plan"] = json.dumps(values["plan"], allow_nan=False)
    return replace(config, **values)


def contributor(config: Any, owner: str) -> Any:
    return next(
        (r for r in config.contributors if r.owner == owner),
        skin_avbd_settings.AvbdContributor(owner),
    )


def effective(config: Any, row: Any, name: str) -> Any:
    if row.patch_remesh_density is None:
        return replace(row, patch_remesh_density=config.patch_remesh_density)
    return row


def configure_contributor(config: Any, owner: str, values: dict[str, Any]) -> Any:
    current = contributor(config, owner)
    if isinstance(values.get("limb"), dict):
        values = values | {"limb": replace(current.limb or SkinLimb(), **values["limb"])}
    changed = replace(current, **values)
    if current == changed:
        return config
    rows = {r.owner: r for r in config.contributors}
    if changed == skin_avbd_settings.AvbdContributor(owner):
        rows.pop(owner, None)
    else:
        rows[owner] = changed
    return replace(config, contributors=tuple(rows.values()))


def inputs(document: Any) -> set[Any]:
    ports = set()
    for row in skin_sources.contributors(document):
        selected = skin_source_policy.profile(document, document.object(row.owner))
        for role in selected.roles:
            ref = SurfaceReference(row.owner, role, row.instance)
            ports.update(anatomical_surfaces.inputs(ref))
    return ports


def reason(document: Any) -> str:
    sources = skin_sources.contributors(document)
    if not any(s.kind == "SCP" for s in sources):
        return "AVBD draft construction needs an SCP root."
    for row in sources:
        item = document.object(row.owner)
        selected = skin_source_policy.profile(document, item)
        if selected.reason:
            return f"{item.name}: {selected.reason}"
        if set(selected.roles) - set(anatomical_surfaces.roles(item, document.registry.records)):
            return f"AVBD needs corresponding base and finished surfaces for {item.name}."
    return ""


def signature(document: Any) -> tuple[str, ...]:
    from anthroforge.core.tissues import TissueVCP

    tree = [(e.id, e.parent, e.attachment) for e in document.entities]
    tissues = [(o.id, skin_source_policy.profile(document, o))
               for o in document.objects if isinstance(o, TissueVCP)]
    record = document.guiding_surface.draft_settings.configuration("AVBD")
    from anthroforge.core import guide_passes
    passes = guide_passes.signature(document.guiding_surface)
    base = tuple(map(repr, (record, tree, tissues)))
    return (*base, repr(passes)) if passes else base
