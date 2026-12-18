"""Validate and publish independent regions through ordinary Membrane creation."""

from dataclasses import dataclass, replace
from typing import Any
from uuid import uuid4

import igl

from .. import guide_paint, membrane_input, mirror_operations
from . import checkpoint, footprint
from .model import Surface


@dataclass(frozen=True, eq=False)
class Candidate:
    region: footprint.Region
    preview: Any = None
    error: str = ""


def evaluate(doc, resources, draft, region, cancel):
    try:
        ready = guide_paint.prepare(doc, resources, region.rows, region.interior, cancel,
                                    draft.target.checkpoint, region.protected)
        mesh = Surface.read(ready.mesh)
        loops = igl.boundary_loop_all(mesh.f)
        if igl.facet_components(mesh.f)[0] != 1 or len(loops) != len(region.rows):
            raise ValueError("An opening or connection was lost. Adjust the boundary.")
        area = float(igl.doublearea(mesh.v, mesh.f).sum() * 5000)
        if abs(area - region.area) > .05 * region.area:
            warnings = (*region.warnings, f"Boundary smoothing changed area to {area:.2f} cm².")
            region = replace(region, warnings=warnings)
        return Candidate(region, ready)
    except ValueError as exc:
        return Candidate(region, error=str(exc))


def preview(doc, resources, draft, cancel):
    def check():
        if cancel.is_set():
            raise InterruptedError("Cancelled outline.")
    guide = checkpoint.surface(resources, draft.target)
    rows = footprint.solve(guide, draft, check)
    result = []
    for region in rows:
        check()
        result.append(evaluate(doc, resources, draft, region, cancel.handle))
    selected = tuple(i for i, item in enumerate(result)
                     if item.preview and (i == 0 or item.region.area >= 1))
    return replace(draft, result=tuple(result), selected=selected, review="")


def select(draft, indices):
    indices = tuple(map(int, indices))
    if len(set(indices)) != len(indices) or any(i < 0 or i >= len(draft.result) for i in indices):
        raise ValueError("Choose available regions once each.")
    if any(draft.result[i].error for i in indices):
        raise ValueError("Correct invalid regions before selecting them.")
    return replace(draft, selected=indices)


def planes(doc, preview):
    item = preview.surface
    simulated = replace(doc, objects=(*doc.objects, item))
    mirrors = simulated.mirrors
    return tuple(mirrors.plane(p) for p in mirrors.instances.values() if p.source == item.id)


def approved(session, draft):
    checkpoint.require(session, draft)
    if not draft.selected or draft.review:
        raise ValueError("Review the placement and select a valid region first.")
    values = [draft.result[i].preview for i in draft.selected]
    if any(p is None or p.guide != draft.target.asset for p in values):
        raise ValueError("Calculate an outline on the current checkpoint.")
    if len(values) > 1:
        membrane_input.disjoint(values)
    if draft.mirror and not all(planes(session.document, p) for p in values):
        raise ValueError("No mirror rule here. Turn off Mirror to create one side.")
    return values


def create(session, draft):
    previews = approved(session, draft)
    created = []
    for i, p in enumerate(previews, 1):
        name = draft.name if len(previews) == 1 else f"{draft.name} {i}"
        # Duplicate imports share the geometry but must never install the same object ID.
        fresh = replace(p, surface=replace(p.surface, id=str(uuid4())))
        key = guide_paint.install(session, fresh, name, "", True)
        if not draft.mirror:
            mirror_operations.configure(session, key, inherit=False)
        created.append(key)
    return created
