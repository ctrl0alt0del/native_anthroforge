"""Retained target-relative goals consume shared providers without rewriting tissue sources."""

from typing import Any, cast

from anthroforge.native import binding_batches, components, point_attachments, topology
from anthroforge.native.binding_batches import BindingBatch

from . import surface_providers, surface_queries, tissue_fields
from .object_frames import Frames


def capture(
    engine: Any, document: Any, resources: Any, item: Any, reference: Any, cancel: int
) -> Any:
    mesh = resources.meshes[item.rest_result.asset].mesh
    frame = Frames(engine, document).world(item.id)
    positions = components.transformed(engine, mesh.array(0), frame)
    provider = surface_providers.get(engine, document, resources.meshes, reference)
    surfaces = surface_queries.inputs(engine, document, resources.meshes, [reference], cancel)
    handles, frames = surfaces
    _, records = point_attachments.capture(engine, handles, frames, positions, cancel=cancel)
    _, signature = tissue_fields.mesh_domain(mesh)
    return BindingBatch(records), provider.asset_id, signature


def resolve(engine: Any, document: Any, resources: Any, item: Any, cancel: int) -> dict[str, Any]:
    rows = [r for r in item.constraints if r.reference is not None]
    if not rows:
        return {}
    domain = tissue_fields.domain(resources, item, "REST")
    frame = Frames(engine, document).world(item.id)
    args = engine, document, resources, item
    return {r.id: goals(*args, r, domain, frame, cancel) for r in rows}


def goals(
    engine: Any, document: Any, resources: Any, item: Any, row: Any, domain: Any, frame: Any,
    cancel: int,
) -> Any:
    batch, material = required_batch(resources, row, domain), row.material_asset
    provider = surface_providers.get(engine, document, resources.meshes, row.reference)
    if remeshed_layer(resources, row, provider, cancel):
        batch, material = relocated(engine, document, resources, item, row, provider, cancel)
    frames = surface_providers.binding_frames(
        provider, resources.meshes, material, batch.records, cancel
    )
    return binding_batches.positions(engine, frames, frame, row.offset, cancel)


def remeshed_layer(resources: Any, row: Any, provider: Any, cancel: int) -> bool:
    """A rebuild remeshed the goal's guide layer since the goal was captured."""
    if row.reference.role != "GUIDE_LAYER" or row.material_asset == provider.asset_id:
        return False
    old = resources.meshes[row.material_asset].mesh
    return not topology.same_topology(old, provider.resource.mesh, cancel)


def relocated(
    engine: Any, document: Any, resources: Any, item: Any, row: Any, provider: Any, cancel: int
) -> Any:
    """Recapture from the rest surface, which follows the guide; cached per guide mesh."""
    key = row.binding_asset + "@" + provider.asset_id
    if key not in resources.bindings:
        batch, _, _ = capture(engine, document, resources, item, row.reference, cancel)
        resources.bindings[key] = batch
    return resources.bindings[key], provider.asset_id


def required_batch(resources: Any, row: Any, domain: Any) -> BindingBatch:
    batch = resources.bindings.get(row.binding_asset)
    if batch is None or len(batch.records) != domain[0] or row.topology != domain[1]:
        raise ValueError(
            "Target region no longer matches its rest topology; explicitly rebind or unlink it."
        )
    return cast(BindingBatch, batch)
