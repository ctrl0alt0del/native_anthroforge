"""Editable skin records; accepted arrays are owned by resource storage."""

from typing import Any

from anthroforge.core.results import ReadRevision
from anthroforge.core.skin import (
    DeformationSettings,
    FittedShortcut,
    Skin,
    SkinContributor,
    SkinStage,
    TopologySettings,
)


def result(value: dict[str, Any]) -> SkinStage:
    reads = tuple(
        ReadRevision(**(row | {"membership": tuple(row.get("membership", ()))}))
        for row in value.get("inputs", ())
    )
    return SkinStage(**(value | {"inputs": reads, "pending": tuple(value.get("pending", ())),
                                "mirror_assets": tuple(value.get("mirror_assets", ()))}))


def decode(value: dict[str, Any] | None) -> Skin:
    data = dict(value or {})
    data["reference_sources"] = tuple(data.get("reference_sources", ()))
    for key in ("draft_settings", "applied_draft", "migration_draft", "checkpoints", "envelope_settings"):
        data.pop(key, None)
    data["deformation_settings"] = DeformationSettings(**data.get("deformation_settings", {}))
    data["topology_settings"] = decode_topology(data.get("topology_settings", {}))
    data.pop("envelope", None)
    for name in ("topology", "pending_topology", "final"):
        data[name] = result(data.get(name, {}))
    data["contributors"] = tuple(contributor(row) for row in data.get("contributors", ()))
    data["fits"] = tuple(fitted(row) for row in data.get("fits", ()))
    return Skin(**data)


def decode_topology(values: dict[str, Any]) -> TopologySettings:
    topology = dict(values)
    for name in ("plane_origin", "plane_normal"):
        if name in topology:
            topology[name] = tuple(topology[name])
    return TopologySettings(**topology)


def contributor(value: dict[str, Any]) -> SkinContributor:
    # Pre-release schema-7 snapshots may contain the superseded physical Fiber radius.
    data = dict(value)
    from .skin_avbd_configuration import FIELDS as AVBD_FIELDS
    from .skin_field_configuration import FIELDS as FIELD_FIELDS

    for name in AVBD_FIELDS | FIELD_FIELDS | {"fiber_radius"}:
        data.pop(name, None)
    return SkinContributor(**data)


def fitted(value: dict[str, Any]) -> FittedShortcut:
    reads = result({"inputs": value.get("inputs", ())}).inputs
    return FittedShortcut(**(value | {"inputs": reads}))
