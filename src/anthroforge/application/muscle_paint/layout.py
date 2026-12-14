"""Build explicit open rails and ordered branch junctions from resolved strips."""

from dataclasses import dataclass, replace
from typing import Any

import numpy as np
from scipy.spatial import cKDTree

from anthroforge.core.construction import CurvePoint
from anthroforge.core.curve_engines import GeodesicSettings
from anthroforge.core.curve_uses import CurveUse
from anthroforge.core.fibers import Fiber
from anthroforge.core.junctions import Junction, PointRef
from anthroforge.core.membranes import Membrane
from anthroforge.core.surface_branches import SurfaceBranch

from .. import guide_landmarks, object_revisions
from . import refinements
from .geometry import interpolate, length, stations
from .model import identity
from .neighborhood import project
from .ribbon import normals as surface_normals


@dataclass
class Request:
    document: Any
    resources: Any
    draft: Any
    options: Any
    parts: list
    cancel: int
    steer: bool = False

    @property
    def mesh(self):
        return self.resources.meshes[self.draft.asset].mesh

    @property
    def previous(self):
        return self.document.object(self.draft.membrane) if self.draft.membrane else None


def offsets(part, xyz, normals, cancel=0):
    height = np.zeros(xyz.shape[:-1])
    for edit in part.height:
        distance, ids = cKDTree(edit.points).query(xyz)
        same = (normals * np.asarray(edit.normals)[ids]).sum(-1) > 0.5
        radius = np.min(np.asarray(edit.widths)[ids], axis=-1)
        same &= distance <= radius
        if edit.regions and same.any():
            same[same] = refinements.contains(edit.regions, xyz[same], cancel)
        weight = np.maximum(0, 1 - (2 * distance / edit.width)**2)**2
        height += same * weight * edit.clearance
    return height


def surface(mesh, part):
    normals = surface_normals(mesh, part)
    xyz = part.patch.points
    return xyz + offsets(part, xyz, normals)[:, None] * normals, normals


def target(request, part, fractions):
    xyz = part.sample(fractions)
    if part.boundary >= 0:
        main = request.parts[0].edges[:, part.boundary]
        values = np.interp(fractions, [0, 1], part.interval)
        roots = interpolate(stations(main), main, values)
        xyz[:, 0] = project(request.mesh, roots, request.cancel)[0]
    hits, normals, _ = project(request.mesh, xyz, request.cancel)
    if np.any(length(hits - xyz) > 1e-7):
        raise ValueError(f"Move the edge of stroke {part.index + 1} onto the drawing layer.")
    height = offsets(part, hits, normals, request.cancel)
    return hits, height, hits + height[..., None] * normals


def previous_group(request, index):
    prior = request.previous
    if not prior:
        return ()
    if index == 0:
        return prior.main or tuple(u.curve for u in prior.curves)
    return prior.branches[index - 1].curves if index <= len(prior.branches) else ()


def roles(before, size):
    if not before:
        return [None] * size
    shared = min(size, len(before))
    result = [None] * size
    original = np.linspace(0, len(before)-1, shared)
    for old, new in zip(original, np.linspace(0, size-1, shared), strict=True):
        result[round(new)] = before[round(old)]
    return result


def root_ids(request, index, size):
    prior = request.previous
    old = prior.branches[index - 1].junctions if prior and index <= len(prior.branches) else ()
    return [key or identity() for key in roles(old, size)]


def connectors(request, layout):
    result = {}
    for i, part in enumerate(request.parts[1:], 1):
        knots = np.interp(layout[i], [0, 1], part.interval)
        ids = root_ids(request, i, len(knots))
        result[i] = list(zip(knots, ids, strict=True))
    return result


def main_samples(part, edge, connections, xyz, heights):
    axis = stations(part.edges[:, edge])
    samples = [(s, "") for s in axis if all(abs(s - r) > 1e-8 for r, _ in connections)]
    combined = sorted([*samples, *connections])
    positions = [s for s, _ in combined]
    roots = [key for _, key in combined]
    samples = interpolate(axis, part.edges[:, edge], positions)
    return samples, np.interp(positions, axis, heights), roots


def control_indices(xyz, height, roots, tolerance):
    selected = {0, len(xyz)-1, *(i for i, key in enumerate(roots) if key)}
    samples = np.c_[xyz, height]
    stack = list(zip(sorted(selected), sorted(selected)[1:], strict=False))
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        error = deviation(samples[a:b+1])
        i = a + int(error.argmax())
        if a < i < b and error.max() > tolerance:
            selected.add(i)
            stack.extend([(a, i), (i, b)])
    return sorted(selected)


def deviation(samples):
    line = samples[-1] - samples[0]
    if line @ line < 1e-20:
        raise ValueError("Open the painted path before generating.")
    t = np.clip((samples - samples[0]) @ line / (line @ line), 0, 1)
    return length(samples - samples[0] - t[:, None] * line)


def controls(request, old, xyz, height, roots):
    indices = control_indices(xyz, height, roots, request.options.tolerance * 0.25)
    hits = guide_landmarks.snap(request.document, request.resources, xyz[indices],
                                request.cancel, request.draft.layer)
    prior = roles(old.points if old else (), len(indices))
    result = []
    for i, hit, existing in zip(indices, hits, prior, strict=True):
        point = existing or CurvePoint()
        result.append(replace(point, position=hit.position, guide=hit, junction=roots[i],
                              clearance=float(height[i])))
    return tuple(result)


def rail(request, old_id, samples, label, shared):
    old = request.document.object(old_id) if old_id else None
    points = controls(request, old, *samples)
    if shared:
        root = shared[points[0].junction]
        first = replace(points[0], guide=root.guide, position=root.position,
                        clearance=root.clearance)
        points = (first, *points[1:])
    if old:
        return object_revisions.authored(old, replace(old, points=points))
    name = f"{request.draft.name} Fiber {label}"
    return Fiber(name=name, points=points, engine_settings=GeodesicSettings())


def samples_for(request, index, j, count, links, xyz, heights):
    roots = [""] * len(xyz)
    if index:
        roots[0] = links[index][j][1]
    elif j in (0, count - 1):
        edge = int(j > 0)
        pairs = [p for i, values in links.items() if request.parts[i].boundary == edge
                 for p in values]
        if pairs:
            return main_samples(request.parts[0], edge, pairs, xyz, heights)
    return xyz, heights, roots


def lateral_drift(part):
    axis = stations(part.xyz)
    along = (part.tangent * part.flow).sum(1)
    across = (part.side * part.flow).sum(1)
    slopes = np.divide(across, along, out=np.zeros_like(along), where=np.abs(along) > 0.2)
    distance = np.cumsum((slopes[:-1] + slopes[1:]) * 0.5 * np.diff(axis))
    return np.r_[0, distance] - axis * distance[-1] / axis[-1]


def rail_targets(request, part, positions):
    material, height, _ = target(request, part, positions)
    if request.steer and len(positions) > 2:
        width = np.ptp(part.width, axis=1)
        drift = np.clip(lateral_drift(part), -width / 5, width / 5)
        weights = 4 * positions * (1 - positions)
        distance = part.width[:, 0] + positions[:, None] * width + weights[:, None] * drift
        proposed = part.sections.sample(distance)
        proposed[:, 0] = material[:, 0]
        material, axes, _ = project(request.mesh, proposed, request.cancel)
        height = offsets(part, material, axes, request.cancel)
    return material, height


def group(request, index, layout, links, shared):
    positions = layout[index]
    xyz, height = rail_targets(request, request.parts[index], positions)
    prior = roles(previous_group(request, index), len(positions))
    for j, key in enumerate(prior):
        samples = samples_for(request, index, j, len(positions), links, xyz[j], height[j])
        yield rail(request, key, samples, f"{index + 1}.{j + 1}", shared)


def branch(request, main, group, index, links):
    edge = request.parts[index].boundary
    boundary = main[0 if edge == 0 else -1].id
    prior = request.previous
    key = prior.branches[index - 1].id if prior and index <= len(prior.branches) else identity()
    roots = tuple(k for _, k in links[index])
    return SurfaceBranch(boundary, tuple(c.id for c in group), roots, key)


def membrane(request, groups, branches):
    curves = tuple(CurveUse(c.id) for group in groups for c in group)
    main = tuple(c.id for c in groups[0]) if branches else ()
    kind = "BRANCHED" if branches else "LOFT"
    settings = dict(curves=curves, kind=kind, main=main, branches=branches)
    if request.previous:
        prior = request.previous
        value = replace(prior, **settings, alignment=(), across=())
        return object_revisions.authored(prior, value)
    return Membrane(name=request.draft.name, support_layer=request.draft.layer, **settings)


def construct(request, layout):
    links = connectors(request, layout)
    main = tuple(group(request, 0, layout, links, {}))
    shared = {p.junction: p for c in main for p in c.points if p.junction}
    junctions = tuple(Junction(PointRef(c.id, p.id), p.junction)
                      for c in main for p in c.points if p.junction)
    groups, branches = [main], []
    for index in links:
        children = tuple(group(request, index, layout, links, shared))
        groups.append(children)
        branches.append(branch(request, main, children, index, links))
    return groups, junctions, membrane(request, groups, tuple(branches))
