"""Surface authoring uses shared curves, validation and asynchronous layout transactions."""

from dataclasses import replace
from functools import partial
from typing import Any

from anthroforge.core.mirroring import SymmetricHalf
from anthroforge.core.surfaces import Surface

from . import (
    authored_jobs,
    curve_consumers,
    object_operations,
    surface_jobs,
)


def create(session, **options):
    raise ValueError("Curve and Fiber surface creation is retired. Draw a Membrane on the guide.")


def editable(session: Any, target: str) -> Surface:
    item = object_operations.editable(session, target)
    if not isinstance(item, Surface) or not item.curves:
        raise ValueError("Select a curve surface.")
    return item


def configured(item: Surface, values: dict[str, Any]) -> Surface:
    allowed = {"name", "exact", "strips", "patch_resolution", "close_across", "flip"}
    if set(values) - allowed - {"mirrored_rows", "mirror_plane"}:
        raise ValueError("Unknown surface setting.")
    if isinstance(values.get("mirror_plane"), dict):
        values = dict(values, mirror_plane=SymmetricHalf(**values["mirror_plane"]))
    if mirror_layout_changed(item, values):
        values = dict(values, mirror_order=(), across=())
    changed = replace(item, **values)
    if "strips" in values and changed.strips:
        count = len(changed.mirror_order) if changed.mirror_order else len(changed.curves)
        changed = replace(changed, across=(changed.strips - 1,) * (count - 1))
    return changed


def update(session: Any, target: str, **options: Any) -> None:
    item = editable(session, target)
    candidate = configured(item, options)
    if mirror_layout_changed(item, options):
        return configure_mirroring(session, candidate)
    object_operations.install(session, candidate)


def configure_mirroring(session: Any, candidate: Surface) -> None:
    from .construction_policy import require_topology_edit

    require_topology_edit(session.document, candidate.id)
    authored_jobs.begin(session, partial(surface_jobs.enqueue, session, candidate, True))


def mirror_layout_changed(item: Surface, values: dict[str, Any]) -> bool:
    plane = values.get("mirror_plane", item.mirror_plane)
    if isinstance(plane, dict):
        plane = SymmetricHalf(**plane)
    return values.get("mirrored_rows", item.mirrored_rows) != item.mirrored_rows or (
        item.mirrored_rows and plane != item.mirror_plane
    )


def realign(session: Any, target: str) -> str:
    from .construction_policy import require_topology_edit

    item = editable(session, target)
    if item.mirrored_rows:
        require_topology_edit(session.document, target)
    return authored_jobs.begin(session, partial(surface_jobs.enqueue, session, item, True))


def source(session: Any, target: str, curve: str, **values: Any) -> None:
    item = editable(session, target)
    use = next((u for u in item.curves if u.curve == curve), None)
    if use is None or set(values) - {"mode", "reverse", "start", "span", "samples"}:
        raise ValueError("Select a surface source and supported consumption settings.")
    if "mode" in values:
        use = curve_consumers.rebound_use(session, use, values.pop("mode"))
    changed = replace(use, **values)
    object_operations.install(
        session,
        replace(item, curves=tuple(changed if u.curve == curve else u for u in item.curves)),
    )


def order(session: Any, target: str, curves: list[str]) -> None:
    from .surface_sources import assign

    item = editable(session, target)
    if item.branches:
        raise ValueError("Remove branches before changing the main source order.")
    if len(curves) != len(item.curves) or set(curves) != {u.curve for u in item.curves}:
        raise ValueError("Reordering requires every surface source exactly once.")
    assign(session, target, curves)
