"""Tissue lifecycle and typed configuration shared by desktop and headless authoring."""

from collections.abc import Collection
from dataclasses import asdict, replace
from typing import Any

from anthroforge.core import tissue_parts, tissue_policy, tissue_presets
from anthroforge.core.inflation_modes import DIRECTIONAL, require
from anthroforge.core.membranes import DirectMembrane
from anthroforge.core.tissue_settings import TissuePart
from anthroforge.core.tissues import TissueVCP

from . import guided_creation, object_operations, tissue_codec, tissue_tasks
from .operations import require_name

CONFIGURATION = frozenset(
    ("classification", "color", "both_sides", "reverse", "resolution")
)


def create(
    session: Any,
    source: str = "",
    name: str = "Tissue",
    preset: str = "MUSCLE",
    layer: str = "",
    fibers: list[str] | None = None,
) -> str | dict[str, str]:
    if fibers is not None:
        raise ValueError("Draw a Membrane before creating Tissue. Fiber lists are retired.")
    return create_from_source(session, source, name, preset, layer)


def create_from_source(session, source, name, preset, layer):
    source_item = guided_creation.source(session, source, layer)
    item = definition(source_item, name, preset)
    tissue_policy.validate(item, session.document.registry.records)
    from anthroforge.core.guide_support import identity
    guide = session.document.guiding_surface.with_successor(identity(source_item))
    session.replace_document(objects=(*session.document.objects, item), guiding_surface=guide)
    tissue_tasks.schedule(session, {item.id}, explicit=True)
    return item.id


def definition(source_item: Any, name: str, preset: str) -> TissueVCP:
    return TissueVCP(
        name=require_name(name),
        source=source_item.id,
        preset=preset,
        **tissue_presets.settings(source_item, preset),
    )


def tissue(session: Any, target: str) -> TissueVCP:
    item = object_operations.editable(session, target)
    if not isinstance(item, TissueVCP):
        raise ValueError("Select an anatomical Tissue.")
    return item


def configure(session: Any, target: str, changes: dict[str, Any]) -> None:
    item = tissue(session, target)
    if set(changes) - CONFIGURATION:
        raise ValueError("Unsupported tissue setting; use the dedicated strategy operation.")
    if any(
        key in changes and changes[key] != getattr(item, key)
        for key in ("resolution", "both_sides")
    ):
        from .construction_policy import require_topology_edit

        require_topology_edit(session.document, target)
    updated = replace(item, **changes)
    require_transition(session.document, item, updated)
    object_operations.install(session, updated)


def inflation(
    session: Any, target: str, changes: dict[str, Any], part: str = "main", side: str = "a"
) -> None:
    item = tissue(session, target)
    updated = edited_parts(session, item, part, side, changes)
    install_inflation(session, item, updated)


def install_inflation(session: Any, item: TissueVCP, updated: TissueVCP) -> None:
    require_transition(session.document, item, updated)
    require_inflation_topology(session, item, updated)
    object_operations.install(session, updated)


def edited_parts(session: Any, item: TissueVCP, part: str, side: str, changes: Any) -> TissueVCP:
    from .tissue_part_operations import initialize

    active = tissue_parts.active(item)
    if side not in ("a", "b") or part not in {p.id for p in active}:
        raise ValueError("Choose an existing tissue part and side.")
    require_changes(session.document, item, changes, side)
    changes = initialize(session, item, changes, part, side)
    edited = tuple(update_part(p, side, changes) if p.id == part else p for p in active)
    parts = tissue_parts.installed(item, edited)
    if item.neutral and changes.keys() - {"amount", "enabled", "minimum"}:
        return replace(item, parts=parts, neutral=None)
    return replace(item, parts=parts)


def require_transition(document: Any, before: TissueVCP, after: TissueVCP) -> None:
    tissue_policy.validate(after, document.registry.records)
    source = document.object(after.source)
    for _, side, mode in active_directions(after) - active_directions(before):
        require_direction(source, mode, side)


def active_directions(item: TissueVCP) -> set[tuple[str, str, str]]:
    return {
        (part.id, side, settings.mode)
        for part in tissue_parts.active(item)
        for side in (("a", "b") if item.both_sides else ("a",))
        if (settings := getattr(part, side).inflation).enabled and settings.mode in DIRECTIONAL
    }


def require_changes(document: Any, item: TissueVCP, changes: dict[str, Any], side: str) -> None:
    source = document.object(item.source)
    allowed = tissue_policy.inflation_modes(source, document.registry.records)
    require_settings(source, changes)
    if "mode" not in changes:
        return
    mode = changes["mode"]
    require(mode, allowed, "This tissue source")
    require_direction(source, mode, side)


def require_direction(source: object, mode: str, side: str) -> None:
    from . import membrane_field

    try:
        if mode == "SUPERELLIPSE":
            membrane_field.require_strip(source)
        elif mode in DIRECTIONAL:
            membrane_field.require_arrows(source)
    except ValueError as error:
        raise ValueError(f"Direct Membrane side {side.upper()}: {error}") from error


def require_settings(source: object, keys: Collection[str]) -> None:
    if not isinstance(source, DirectMembrane):
        return
    if "profile" in keys:
        raise ValueError("Station profiles are unavailable for Direct Membrane.")
    if "control" in keys:
        raise ValueError("Grid control points are unavailable for Direct Membrane.")


def update_part(part: TissuePart, side: str, changes: dict[str, Any]) -> TissuePart:
    original = getattr(part, side)
    data = asdict(original.inflation)
    data.update(changes)
    return replace(part, **{side: replace(original, inflation=tissue_codec.inflation(data))})


def require_inflation_topology(session: Any, before: TissueVCP, after: TissueVCP) -> None:
    from .construction_policy import require_topology_edit

    def signature(item: TissueVCP) -> tuple[Any, ...]:
        values = [
            getattr(p, s).inflation
            for p in item.parts
            for s in (("a", "b") if item.both_sides else ("a",))
        ]
        return tuple((v.mode == "NORMAL", v.segments if v.mode == "PROFILE" else 0) for v in values)

    if signature(before) != signature(after):
        require_topology_edit(session.document, before.id)
