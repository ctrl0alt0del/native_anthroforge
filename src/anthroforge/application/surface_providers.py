"""Role-aware accepted anatomy surfaces, with an owned mesh lease and exact provenance."""

from dataclasses import dataclass
from typing import Any, cast

from anthroforge.core import anatomical_surfaces, guide_support
from anthroforge.core.entities import IDENTITY, SCP
from anthroforge.core.results import EvaluationResult, Port, geometry_asset
from anthroforge.core.surface_references import SurfaceReference
from anthroforge.native.scene import entity_frame

from . import mirror_surfaces
from .assets import Asset
from .object_frames import Frames


@dataclass(frozen=True)
class SurfaceProvider:
    reference: SurfaceReference
    resource: Asset
    frame: tuple[float, ...]
    result: EvaluationResult
    port: Port
    asset_id: str


def references(document: Any) -> tuple[SurfaceReference, ...]:
    """Surfaces other objects attach to: guide layers and tissues, never an SCP (spec 8)."""
    layers = (SurfaceReference(row.id, "GUIDE_LAYER") for row in document.guiding_surface.layers)
    tissues = (
        SurfaceReference(item.id, role)
        for item in document.registry.anatomy.values()
        for role in anatomical_surfaces.roles(item, document.registry.records)
        if role != "SCP_GEOMETRY"
    )
    return (*layers, *tissues, *mirror_surfaces.references(document))


def normalize(document: Any, target: str | SurfaceReference) -> SurfaceReference:
    if isinstance(target, dict):
        target = SurfaceReference(**target)
    if isinstance(target, SurfaceReference) and target.role == "GUIDE_LAYER":
        if target.instance:
            raise ValueError("A guide layer has no mirrored instance.")
        document.guiding_surface.layer(target.target)
        return target
    return mirror_surfaces.normalize(document, target)


def exists(document: Any, ref: SurfaceReference) -> bool:
    if ref.role == "GUIDE_LAYER":
        return ref.target in {row.id for row in document.guiding_surface.layers}
    return ref.target in document.registry.anatomy


def name(document: Any, ref: SurfaceReference) -> str:
    if ref.role != "GUIDE_LAYER":
        return str(document.object(ref.target).name)
    from .guide_layers import label

    guide = document.guiding_surface
    if any(o.id == ref.target for o in guide.orphans):
        return "Detached checkpoint"
    return label(document, guide.layer(ref.target))


def result(document: Any, ref: SurfaceReference) -> EvaluationResult:
    """The accepted output a reference reads; a guide layer's is its stage."""
    if ref.role == "GUIDE_LAYER":
        return cast(EvaluationResult, document.guiding_surface.layer(ref.target).stage)
    return anatomical_surfaces.result(document.registry.anatomy[ref.target], ref.role)


def snapshot(
    engine: Any, document: Any, meshes: Any, target: str | SurfaceReference
) -> SurfaceProvider:
    ref = normalize(document, target)
    if ref.role == "GUIDE_LAYER":
        return guide_layer(document, meshes, ref)
    return object_provider(engine, document, meshes, ref)


def object_provider(
    engine: Any, document: Any, meshes: Any, ref: SurfaceReference
) -> SurfaceProvider:
    item = document.object(ref.target)
    result = anatomical_surfaces.result(item, ref.role)
    if ref.instance and not isinstance(item, SCP):
        from . import vcp_mirror_assets

        return vcp_mirror_assets.provider(engine, document, meshes, ref, result)
    key = geometry_asset(item) if isinstance(item, SCP) else result.asset
    require_ready(ref, result, key, meshes)
    frame = surface_frame(engine, document, ref, item)
    return SurfaceProvider(ref, meshes[key], frame, result, anatomical_surfaces.port(ref), key)


def guide_layer(document: Any, meshes: Any, ref: SurfaceReference) -> SurfaceProvider:
    """The layer's accepted stage mesh; a guide is built in world space."""
    stage = document.guiding_surface.layer(ref.target).stage
    require_ready(ref, stage, stage.asset, meshes)
    port = anatomical_surfaces.port(ref)
    return SurfaceProvider(ref, meshes[stage.asset], IDENTITY, stage, port, stage.asset)


def surface_frame(engine: Any, document: Any, ref: SurfaceReference, item: Any) -> Any:
    if isinstance(item, SCP):
        frame = entity_frame(engine, item)
    else:
        frame = Frames(engine, document).world(item.id)
    return mirror_surfaces.frame(engine, document, ref, frame)


def require_ready(ref: SurfaceReference, result: EvaluationResult, key: str, meshes: Any) -> None:
    if result.error or result.status in ("failed", "invalid", "cancelled"):
        raise ValueError(f"{ref.role} on {ref.target} failed: {result.error or result.status}")
    if not key or key not in meshes:
        raise ValueError(f"{ref.role} on {ref.target} has no accepted geometry.")


def get(engine: Any, document: Any, meshes: Any, target: str | SurfaceReference) -> SurfaceProvider:
    value = snapshot(engine, document, meshes, target)
    if not value.resource.mesh.counts[3]:
        ref = value.reference
        raise ValueError(f"{ref.role} on {ref.target} is empty; adjust its construction or crop.")
    return value


def inputs(engine: Any, document: Any, meshes: Any, targets: Any) -> tuple[Any, Any]:
    providers = [get(engine, document, meshes, target) for target in targets]
    return [p.resource.mesh.handle for p in providers], [p.frame for p in providers]


def query_references(
    engine: Any, document: Any, meshes: Any, targets: Any
) -> tuple[SurfaceReference, ...]:
    providers = [snapshot(engine, document, meshes, target) for target in targets]
    return tuple(p.reference for p in providers if p.resource.mesh.counts[3])


def ports(document: Any, targets: Any) -> set[Port]:
    """Job inputs; a guide layer reads the output its build provides, not the alias."""
    result: set[Port] = set()
    for ref in (normalize(document, target) for target in targets):
        if ref.role == "GUIDE_LAYER":
            result.add(guide_support.port(document, ref.target))
        else:
            result.update(anatomical_surfaces.inputs(ref))
    return result


def triangle_count(document: Any, meshes: Any, ref: SurfaceReference) -> int:
    if ref.role == "GUIDE_LAYER":
        key = document.guiding_surface.layer(ref.target).stage.asset
        return meshes[key].mesh.counts[3] if key in meshes else 0
    item = document.registry.anatomy.get(ref.target)
    if item is None:
        return 0
    result = anatomical_surfaces.result(item, ref.role)
    key = geometry_asset(item) if isinstance(item, SCP) else result.asset
    return meshes[key].mesh.counts[3] if key in meshes else 0


def binding_frames(
    provider: SurfaceProvider, meshes: Any, reference: str, records: Any, cancel: int
) -> Any:
    from anthroforge.native import material_frame_adapter

    if not reference and provider.reference.role != "SCP_GEOMETRY":
        raise ValueError("Binding has no retained material reference; explicitly rebind.")
    reference = reference or provider.asset_id
    if reference not in meshes:
        raise ValueError("Missing retained material reference; explicitly rebind the attachment.")
    return material_frame_adapter.outputs(
        meshes[reference].mesh, provider.resource.mesh, provider.frame, records, cancel
    )
