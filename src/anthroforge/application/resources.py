"""Typed resource ownership; snapshots retain allocations independently of live catalogues."""

from collections.abc import Iterable, MutableMapping
from dataclasses import dataclass, field

from anthroforge.core.construction import Curve
from anthroforge.core.document import Document
from anthroforge.core.entities import SCP
from anthroforge.core.fibers import AttachedCurve
from anthroforge.core.guide_support import witnesses
from anthroforge.core.object_registry import Authored
from anthroforge.core.points import Point
from anthroforge.core.reference_images import ReferenceImage
from anthroforge.core.surfaces import Surface
from anthroforge.core.tissues import TissueVCP
from anthroforge.native.binding_batches import BindingBatch

from .assets import Asset
from .attachment_assets import AttachmentAsset
from .image_assets import ImageAsset
from .path_assets import PathAsset
from .reconstruction_resources import retain as retain_reconstruction
from .resource_table import ResourceTable
from .skin_assets import SkinAsset
from .skin_assets import references as skin_references
from .tissue_material_resources import retain as retain_materials


@dataclass
class Resources:
    meshes: MutableMapping[str, Asset] = field(default_factory=dict)
    paths: MutableMapping[str, PathAsset] = field(default_factory=dict)
    images: MutableMapping[str, ImageAsset] = field(default_factory=dict)
    attachments: MutableMapping[str, AttachmentAsset] = field(default_factory=dict)
    bindings: MutableMapping[str, BindingBatch] = field(default_factory=dict)
    skin: MutableMapping[str, SkinAsset] = field(default_factory=dict)
    evidence: MutableMapping[str, bytes] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for kind in self.__dataclass_fields__:
            setattr(self, kind, ResourceTable(getattr(self, kind)))

    def versions(self) -> tuple[tuple[int, int], ...]:
        return tuple(
            (id(table), table.version)
            for table in (getattr(self, name) for name in self.__dataclass_fields__)
        )

    def snapshot(self) -> "Resources":
        return Resources(**{kind: getattr(self, kind) for kind in self.__dataclass_fields__})

    def selected(self, document: Document) -> "Resources":
        keys = self.required_keys(document)
        self.require_keys(keys)
        return Resources(
            **{
                kind: {key: getattr(self, kind)[key] for key in required}
                for kind, required in keys.items()
            }
        )

    def required_keys(self, document: Document) -> dict[str, set[str]]:
        return self.retain_dependencies(referenced(document))

    def retain_dependencies(self, keys: dict[str, set[str]]) -> dict[str, set[str]]:
        pending = list(keys["paths"])
        while pending:
            path = self.paths.get(pending.pop())
            if path is None:
                continue
            if path.guide_asset:
                keys["meshes"].add(path.guide_asset)
            if isinstance(path.authored, AttachedCurve):
                retain_fiber_capture(path.authored, keys, pending)
        for key in keys["attachments"]:
            if key in self.attachments:
                keys["meshes"].update(t.material_asset for t in self.attachments[key].targets)
        return keys

    def require(self, document: Document) -> None:
        self.require_keys(self.required_keys(document))

    def require_keys(self, required: dict[str, set[str]]) -> None:
        for kind, keys in required.items():
            missing = keys - getattr(self, kind).keys()
            if missing:
                raise ValueError(
                    f"Project is missing required {kind}: {', '.join(sorted(missing))}"
                )


def retain_fiber_capture(fiber: AttachedCurve, keys: dict[str, set[str]], pending: list[str]) -> None:
    if fiber.attachment_asset:
        keys["attachments"].add(fiber.attachment_asset)
    if fiber.edit and fiber.edit.baseline not in keys["paths"]:
        keys["paths"].add(fiber.edit.baseline)
        pending.append(fiber.edit.baseline)


def referenced(document: Document) -> dict[str, set[str]]:
    result = references(document.entities, document.objects)
    result["meshes"].update(
        key
        for r in document.external_references
        for key in (r.surface_asset, r.surface_base)
        if key
    )
    meshes, buffers = skin_references(document)
    result["meshes"].update(meshes)
    result["skin"] = buffers
    retain_reconstruction(document, result)
    return result


def references(entities: Iterable[SCP], objects: Iterable[Authored]) -> dict[str, set[str]]:
    entities, objects = tuple(entities), tuple(objects)
    meshes = mesh_references(entities, objects)
    paths = {o.result.asset for o in objects if isinstance(o, Curve)}
    paths.update(o.edit.baseline for o in objects if isinstance(o, AttachedCurve) and o.edit)
    paths.update(tissue_bases(objects, "CURVE"))
    images = {o.source for o in objects if isinstance(o, ReferenceImage)}
    attachments = {o.attachment_asset for o in objects if isinstance(o, AttachedCurve)}
    groups = dict(meshes=meshes, paths=paths, images=images, attachments=attachments)
    groups["bindings"] = {
        r.binding_asset for o in objects if isinstance(o, TissueVCP) for r in o.constraints
    }
    retain_materials(objects, groups)
    return {key: values - {""} for key, values in groups.items()}


def mesh_references(entities: Iterable[SCP], objects: Iterable[Authored]) -> set[str]:
    from anthroforge.core.results import geometry_asset

    meshes = {geometry_asset(e) for e in entities}
    meshes.update(e.primitive.source for e in entities if e.primitive)
    meshes.update(key for o in objects if isinstance(o, Surface) for key in (o.result.asset, o.accepted_chart))
    return meshes | tissue_meshes(objects) | binding_meshes(objects)


def tissue_meshes(objects: Iterable[Authored]) -> set[str]:
    rows = tuple(objects)
    charts = {item.base_state.chart for item in rows if isinstance(item, TissueVCP)}
    return charts | tissue_bases(rows, "SURFACE") | {
        result.asset
        for item in rows
        if isinstance(item, TissueVCP)
        for result in (
            item.result,
            item.rest_result,
            item.intrinsic_result,
            item.final_result,
        )
    }


def binding_meshes(objects: Iterable[Authored]) -> set[str]:
    rows = tuple(objects)
    fields = {s.material_asset for o in rows if isinstance(o, AttachedCurve) for s in o.supports}
    pins = {b.material_asset for o in rows if isinstance(o, AttachedCurve) for b in o.bindings}
    curves = (o for o in rows if isinstance(o, AttachedCurve))
    pins.update(b.guide.asset for o in curves for b in o.bindings if b.guide)
    regions = {r.material_asset for o in rows if isinstance(o, TissueVCP) for r in o.constraints}
    guides = {o.guide.asset for o in rows if isinstance(o, Point) and o.guide}
    guides.update(h.asset for item in rows if hasattr(item, "loops") for h in item.hits())
    guides.update(o.guide_interior.asset for o in rows if isinstance(o, Surface) and o.guide_interior)
    guides.update(h.asset for o in rows if isinstance(o, TissueVCP) for h in witnesses(o))
    guides.update(p.guide.asset for obj in rows if isinstance(obj, Curve) for p in obj.points if p.guide)
    return fields | pins | regions | guides


def tissue_bases(objects: Iterable[Authored], kind: str) -> set[str]:
    return {
        item.base_result.asset
        for item in objects
        if isinstance(item, TissueVCP) and item.base_state.kind == kind
    }
