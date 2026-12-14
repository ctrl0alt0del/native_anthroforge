"""Resolve each accepted edit once. Inspection, display and fitting share this geometry."""
from dataclasses import dataclass, replace

import numpy as np

from . import coverage, patch, strips
from .geometry import rows, unit


@dataclass(frozen=True, eq=False)
class RibbonPart(strips.Coordinates):
    index: int
    xyz: np.ndarray
    normals: np.ndarray
    width: np.ndarray
    tangent: np.ndarray
    side: np.ndarray
    flow: np.ndarray
    height: tuple
    boundary: int
    interval: tuple
    sheet: int
    sections: coverage.Sections
    patch: patch.Patch


@dataclass(frozen=True, eq=False)
class Snapshot:
    parts: tuple[RibbonPart, ...]
    roots: tuple
    correction: str = ""


def root_options(main, todo):
    for child, stroke in todo:
        for number, (_, station, edge, _) in enumerate(strips.choices(main, child)):
            position = tuple(main.edges[station, edge].tolist())
            yield child.index, number, stroke.root == number, position


def freeze(part):
    for owner in (part, part.patch, part.sections, part.sections.left, part.sections.right):
        for data in vars(owner).values():
            if isinstance(data, np.ndarray):
                data.flags.writeable = False
    part.height = tuple(part.height)
    return RibbonPart(**vars(part))


def normals(mesh, part):
    patch = part.patch
    a, b, c = mesh.array(0)[mesh.array(3)[patch.parents]].transpose(1, 0, 2)
    faces = unit(np.cross(b - a, c - a))
    result = np.zeros_like(patch.points)
    np.add.at(result, patch.triangles, faces[:, None, :])
    return unit(result)


def conform(mesh, part, cancel):
    limits = np.c_[np.maximum(0, -part.width[:, 0]), np.maximum(0, part.width[:, 1])]
    part.sections = coverage.transverse(mesh, part.xyz, part.side, limits, cancel)
    part.width[:, 0] = np.maximum(part.width[:, 0], -part.sections.left.reach)
    part.width[:, 1] = np.minimum(part.width[:, 1], part.sections.right.reach)
    part.patch = patch.extract(mesh, part, cancel)
    return freeze(part)


def resolve(mesh, draft, cancel):
    try:
        main, todo = strips.directional(draft.strokes)
    except strips.ClosedStroke as error:
        return Snapshot((), (), str(error))
    return resolved_parts(mesh, draft.strokes, main, todo, cancel)


def resolved_parts(mesh, strokes, main, todo, cancel):
    parts = [conform(mesh, strips.refine(main, strokes), cancel)]
    roots = tuple(root_options(main, todo))
    try:
        children = list(strips.branches(main, todo))
    except ValueError as error:
        _, raw = strips.directional(strokes)
        for part, _ in raw:
            parts.append(conform(mesh, strips.refine(part, strokes), cancel))
        return Snapshot(tuple(parts), roots, str(error))
    for branch in children:
        parts.append(conform(mesh, strips.refine(branch, strokes), cancel))
    return Snapshot(tuple(parts), roots)


def attach(mesh, draft, cancel=0):
    snapshot = resolve(mesh, draft, cancel)
    support = set(draft.support)
    for part in snapshot.parts:
        support.update(rows(mesh.array(3)[part.patch.parents]))
    return replace(draft, ribbon=snapshot, support=tuple(sorted(support)))


def for_fit(mesh, draft, cancel):
    result = draft.ribbon or resolve(mesh, draft, cancel)
    if result.correction:
        raise ValueError(result.correction)
    return result.parts
