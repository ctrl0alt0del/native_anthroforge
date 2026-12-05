"""Produce an independently inflated physical counterpart for a guide layer."""

from dataclasses import replace

from anthroforge.core import guide_support
from anthroforge.core.mirroring import MirrorInstance
from anthroforge.native import tissue_inflation, topology

from . import guide_contributions, guide_tissue_boundary, mirror_fiber_captures, skin_capture
from . import vcp_mirror_assets as assets
from .vcp_mirror_construction import Construction


def capture(engine, doc, resources, identity, guide, cancel):
    signature = assets.identity(engine, doc, identity.owner, identity.instance)
    if (cached := retained(doc, resources, identity, signature)) is not None:
        return cached
    rule = doc.mirrors.plane(MirrorInstance(identity.owner, identity.instance))
    try:
        traces = mirror_fiber_captures.Store(doc, resources, identity)
        context = Construction(engine, doc, resources, rule, cancel, traces)
        counterpart = context.build(doc.object(identity.owner))
        return contribution(context, counterpart, identity, guide, signature)
    except (ValueError, RuntimeError) as error:
        item = doc.object(identity.owner)
        layer = guide_support.support(doc, item)
        raise ValueError(f"{item.name}: unplaceable mirrored VCP on guide layer {layer}. {error}") from error


def world_mesh(mesh, frame, cancel):
    return topology.finalize_surface(tissue_inflation.source(mesh, frame, cancel), None, cancel)


def contribution(ctx, item, identity, guide, signature):
    cancel = ctx.cancel.handle
    row = skin_capture.surface(
        ctx.engine, ctx.document, ctx.resources, replace(identity, instance="")
    )
    base, faces = guide_contributions.material_samples(
        ctx.document, ctx.resources, item, guide, row, cancel
    )
    products = {assets.key(signature, "TISSUE_FINAL"): world_mesh(row.mesh, row.frame, cancel)}
    if item.base_state.kind == "SURFACE":
        original = ctx.assets[item.base_result.asset].mesh
        products[assets.key(signature, "TISSUE_BASE")] = world_mesh(original, row.frame, cancel)
    result = physical(item, identity, signature, products, base, faces)
    result.mirror_captures = ctx.traces.written
    return result


def physical(item, identity, signature, products, base, faces):
    mesh = products[assets.key(signature, "TISSUE_FINAL")]
    collision, samples = mesh, base
    if item.base_state.kind == "SURFACE":
        collision, samples = guide_tissue_boundary.physical(mesh, base)
    owner_key = item.id + "/" + identity.instance
    return guide_contributions.Contribution(
        item.id, owner_key, signature, collision, samples, faces, products, base
    )


def retained(doc, resources, identity, signature):
    item = doc.object(identity.owner)
    index = doc.guiding_surface.index(guide_support.support(doc, item)) + 1
    stage = doc.guiding_surface.layers[index].stage
    key = assets.key(signature, "TISSUE_FINAL")
    if key not in stage.mirror_assets or key not in resources.meshes:
        return None
    data = resources.skin[stage.data].arrays
    keys = [assets.key(signature, role) for role in ("TISSUE_BASE", "TISSUE_FINAL")]
    products = {k: resources.meshes[k].mesh for k in keys if k in stage.mirror_assets}
    result = physical(item, identity, signature, products, data["base_" + key], data["faces_" + key])
    result.mirror_captures = mirror_fiber_captures.retained(data, identity)
    return result
