"""Bound points on a guide layer carry landmarks; a remeshed layer relocates them (A9).

The dense support field is captured on the layer's stage mesh, whose topology survives
transport, so ordinary guide motion needs nothing here. A rebuild may remesh the layer: the
field is then invalid, and the curve is recaptured with its bound points at their landmarks'
resolved positions, in the evaluation that noticed it, through the shared edit recapture.
"""

from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core.entities import IDENTITY
from anthroforge.core.fibers import AttachedCurve, FiberBinding, FiberEdit
from anthroforge.core.surface_references import SurfaceReference
from anthroforge.native import material_frame_adapter, topology

from . import guide_correspondence

ROLE = "GUIDE_LAYER"


def with_landmarks(document: Any, resources: Any, item: AttachedCurve) -> AttachedCurve:
    """Give every captured binding on a guide layer the landmark of its captured position."""
    bindings = tuple(landmark(document, resources, b) for b in item.bindings)
    return item if bindings == item.bindings else replace(item, bindings=bindings)


def landmark(document: Any, resources: Any, binding: FiberBinding) -> FiberBinding:
    if binding.role != ROLE or binding.attachment is None:
        return replace(binding, guide=None) if binding.guide else binding
    if captured(binding):
        return binding
    stage = document.guiding_surface.layer(binding.target).stage
    mesh = resources.meshes[binding.material_asset].mesh
    row = binding.attachment.binding
    payload = resources.skin.get(stage.data)
    hit = guide_correspondence.captured(stage, mesh, payload, row[:3], row[3:6], binding.target)
    return replace(binding, guide=replace(hit, asset=binding.material_asset))


def captured(binding: FiberBinding) -> bool:
    """The landmark already records this capture: an unchanged anchor keeps its record."""
    guide, row = binding.guide, binding.attachment.binding if binding.attachment else ()
    return (
        guide is not None
        and guide.asset == binding.material_asset
        and tuple(guide.corners) == tuple(int(v) for v in row[:3])
        and tuple(guide.weights) == tuple(row[3:6])
    )


def moved(item: AttachedCurve, old: str, new: str) -> AttachedCurve:
    """The curve reading layer ``new`` wherever it read ``old`` (an emptied layer's removal)."""

    def swap(ref: SurfaceReference) -> SurfaceReference:
        return replace(ref, target=new) if ref.role == ROLE and ref.target == old else ref

    edit = item.edit and replace(item.edit, candidates=tuple(map(swap, item.edit.candidates)))
    return replace(
        item,
        bindings=tuple(moved_binding(b, old, new) for b in item.bindings),
        supports=tuple(replace(s, reference=swap(s.reference)) for s in item.supports),
        support_policy=item.support_policy.remapped(swap),
        edit=edit,
    )


def moved_binding(binding: FiberBinding, old: str, new: str) -> FiberBinding:
    if binding.role != ROLE or binding.target != old:
        return binding
    guide = replace(binding.guide, layer=new) if binding.guide else None
    return replace(binding, target=new, guide=guide)


def remeshed(document: Any, resources: Any, item: AttachedCurve, cancel: int = 0) -> bool:
    """True when a guide layer support was captured on a mesh the layer no longer has."""
    for support in item.supports:
        if support.reference.role != ROLE:
            continue
        stage = document.guiding_surface.layer(support.reference.target).stage
        if support.material_asset == stage.asset or stage.asset not in resources.meshes:
            continue
        old = resources.meshes[support.material_asset].mesh
        if not topology.same_topology(old, resources.meshes[stage.asset].mesh, cancel):
            return True
    return False


def relocated(document: Any, resources: Any, item: AttachedCurve, world: Any) -> AttachedCurve:
    """The curve with its bound points at their landmarks and every binding to recapture."""
    from .attachment_candidates import eligible

    if item.result.asset not in resources.paths:
        raise ValueError(f"{item.name} lost its guide layer capture; explicitly rebind.")
    inverse = np.linalg.inv(np.asarray(world, dtype=float).reshape(4, 4))
    moved = {b.point: local(document, resources, b, inverse) for b in item.bindings}
    points = tuple(replace(p, position=moved[p.id]) if p.id in moved else p for p in item.points)
    edit = FiberEdit(item.result.asset, eligible(document, item.id), tuple(moved), True)
    return replace(item, points=points, edit=edit)


def local(document: Any, resources: Any, binding: FiberBinding, inverse: Any) -> tuple[float, ...]:
    """The landmark's resolved triangle with the binding's own offset and frame terms."""
    if binding.role != ROLE or binding.guide is None or binding.attachment is None:
        raise ValueError("A binding without a guide landmark cannot follow a rebuilt guide layer.")
    stage = document.guiding_surface.layer(binding.target).stage
    hit = guide_correspondence.resolve(stage, resources, binding.guide)
    row = (*hit.corners, *hit.weights, *binding.attachment.binding[6:])
    mesh = resources.meshes[stage.asset].mesh
    frame = material_frame_adapter.outputs(mesh, mesh, IDENTITY, [row], 0).reshape(4, 4)
    return tuple(map(float, inverse[:3, :3] @ frame[:3, 3] + inverse[:3, 3]))
