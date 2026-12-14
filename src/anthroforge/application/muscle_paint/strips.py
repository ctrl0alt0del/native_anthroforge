"""Resolve directional overlaps and explicit roots on the same physical sheet."""

from dataclasses import dataclass, field

import numpy as np
from scipy.spatial import cKDTree

from .coverage import Sections
from .geometry import frame, length, stations, unit
from .patch import Patch


class Coordinates:
    def sample(self, fractions):
        distance = self.width[:, 0] + np.asarray(fractions)[..., None] * np.ptp(self.width, axis=1)
        return self.sections.sample(distance)

    @property
    def edges(self):
        if self.sections is not None:
            return self.sample([0, 1]).transpose(1, 0, 2)
        return self.xyz[:, None] + self.side[:, None] * self.width[..., None]


@dataclass
class Strip(Coordinates):
    index: int
    xyz: np.ndarray
    normals: np.ndarray
    width: np.ndarray
    tangent: np.ndarray
    side: np.ndarray
    flow: np.ndarray
    height: list = field(default_factory=list)
    boundary: int = -1
    interval: tuple = ()
    sheet: int = 0

    sections: Sections | None = None
    patch: Patch | None = None


class ClosedStroke(ValueError):
    """An authored loop can be reopened with an end correction."""


def partition(strokes):
    directions, loops = [], []
    for i, stroke in enumerate(strokes):
        if stroke.mode != "directional":
            continue
        xyz = np.asarray(stroke.points)
        near = length(xyz[0] - xyz[-1]) < max(1e-9, stroke.width / 10)
        closed = near and stations(xyz)[-1] > stroke.width / 2
        target = loops if closed else directions
        target.append((i, stroke))
    return directions, loops


def strip(index, stroke):
    xyz, normals = np.array(stroke.points), np.array(stroke.normals)
    tangent, side = frame(xyz, normals)
    flow = tangent.copy()
    if stroke.flow:
        path = np.array(stroke.flow)
        dist, ids = cKDTree(path).query(xyz)
        near = dist <= stroke.width
        flow[near] = unit(np.gradient(path, axis=0))[ids[near]]
    widths = np.array(stroke.widths) * [-1, 1]
    return Strip(index, xyz, normals, widths, tangent, side, flow, sheet=stroke.sheet)


def contact(main, child):
    dist, ids = cKDTree(main.xyz).query(child.xyz)
    offset = child.xyz - main.xyz[ids]
    across = (offset * main.side[ids]).sum(1)
    edge = main.width[ids, (across > 0).astype(int)]
    same = (main.normals[ids] * child.normals).sum(1) > 0.5
    reach = np.max(np.abs(child.width), axis=1)
    same &= np.abs((offset * main.normals[ids]).sum(1)) < np.maximum(1e-7, reach * 0.6)
    touching = same & (dist <= np.abs(edge) + reach + 1e-8)
    inside = same & (dist <= np.abs(edge) + 1e-8)
    along = np.abs((main.tangent[ids] * child.tangent).sum(1))
    return ids, touching, inside, along, across


def projected_stations(main, child, ids):
    axis = stations(main.xyz)
    offset = child.xyz - main.xyz[ids]
    return axis, axis[ids] + (offset * main.tangent[ids]).sum(1)


def join(main, child, ids, contact_index):
    if np.dot(main.tangent[ids[contact_index]], child.tangent[contact_index]) < 0:
        reverse(child)
        ids = ids[::-1]
    axis, along = projected_stations(main, child, ids)
    widen(main, child, along, axis)
    before, after = along < -1e-8, along > axis[-1] + 1e-8
    for name in ("xyz", "normals", "width", "tangent", "side", "flow"):
        added = getattr(child, name)
        setattr(main, name, np.concatenate((added[before], getattr(main, name), added[after])))


def reverse(part):
    for name in ("xyz", "normals"):
        setattr(part, name, getattr(part, name)[::-1])
    for name in ("tangent", "side", "flow"):
        setattr(part, name, -getattr(part, name)[::-1])
    part.width = -part.width[::-1, ::-1]


def widen(main, child, along, axis):
    selected = (axis >= min(along) - 1e-8) & (axis <= max(along) + 1e-8)
    _, order = cKDTree(child.xyz).query(main.xyz[selected])
    offsets = child.edges[order] - main.xyz[selected, None]
    extent = (offsets * main.side[selected, None]).sum(-1)
    main.width[selected, 0] = np.minimum(main.width[selected, 0], extent.min(1))
    main.width[selected, 1] = np.maximum(main.width[selected, 1], extent.max(1))
    main.flow[selected] = child.flow[order]


def choices(main, child):
    ids, touching, inside, along, across = contact(main, child)
    if main.sheet != child.sheet or not touching.any() or not overlap(main, child, ids):
        return []
    indices = np.flatnonzero(inside[:-1] != inside[1:])
    if not len(indices) and not inside.all():
        indices = np.array([np.flatnonzero(touching)[0]])
    return [(int(i), int(ids[i]), int(across[i] > 0), bool(inside[i])) for i in indices]


def root(main, child, choice):
    i, station, edge, forward = choice
    if not forward:
        reverse(child)
        i = len(child.xyz) - 2 - i
    path = main.edges[:, edge]
    axis = stations(path)
    location = axis[station] + np.dot(child.xyz[i] - path[station], main.tangent[station])
    half = np.ptp(child.width[i]) / 2
    if not half < location < axis[-1] - half:
        raise ValueError(f"Move the root of stroke {child.index + 1} away from the main end.")
    child.interval, child.boundary = (location - half, location + half), edge
    orient_root(child, i + 1, main.tangent[station])
    trim_root(child, path, axis, location, i)


def orient_root(child, start, forward):
    if np.dot(child.side[start], forward) < 0:
        child.side *= -1
        child.width = -child.width[:, ::-1]


def trim_root(child, path, axis, location, i):
    from .geometry import interpolate

    xyz = interpolate(axis, path, location)
    start = i + 1
    while start < len(child.xyz) and length(child.xyz[start] - xyz) < 1e-7:
        start += 1
    if start == len(child.xyz):
        raise ValueError(f"Extend stroke {child.index + 1} beyond the main area.")
    for name in ("xyz", "normals", "width", "tangent", "side", "flow"):
        values = getattr(child, name)
        initial = xyz if name == "xyz" else values[i]
        setattr(child, name, np.vstack([initial, values[start:]]))


def open_message(loops):
    index, _ = loops[0]
    return f"Open stroke {index + 1} with Move start or Move end."


def directional(strokes):
    directions, loops = partition(strokes)
    if loops:
        raise ClosedStroke(open_message(loops))
    return arrange(directions)


def arrange(directions):
    todo = [(strip(i, s), s) for i, s in directions]
    if not todo:
        raise ValueError("Paint the main direction first.")
    main, _ = todo.pop(0)
    while merge_one(main, todo):
        pass
    return main, todo


def overlap(main, child, ids):
    # Width is transverse. A pair of nearby ends cannot bridge an unpainted gap.
    axis, extent = projected_stations(main, child, ids)
    return extent.min() <= axis[-1] + 1e-7 and extent.max() >= -1e-7


def aligned_contact(main, child, ids, touching, along):
    if main.sheet != child.sheet or not touching.any():
        return None
    axis, extent = projected_stations(main, child, ids)
    # A bend past an end can fall inside the brush radius without sharing any length.
    shared = np.flatnonzero(touching & (extent >= -1e-7) & (extent <= axis[-1] + 1e-7))
    if len(shared) and np.min(along[shared]) >= 0.8:
        return shared[0]
    return None


def merge_one(main, todo):
    for index, (child, stroke) in enumerate(todo):
        if stroke.separate:
            continue
        ids, touching, _, along, _ = contact(main, child)
        shared = aligned_contact(main, child, ids, touching, along)
        if shared is not None:
            join(main, child, ids, shared)
            todo.pop(index)
            return True
    return False


def branches(main, todo):
    for child, stroke in todo:
        options = choices(main, child)
        if not options:
            raise ValueError(f"Connect stroke {child.index + 1} directly to an outer main edge.")
        if len(options) > 1 and stroke.root < 0:
            raise ValueError(f"Choose a highlighted root for stroke {child.index + 1}.")
        if stroke.root >= len(options):
            raise ValueError(f"Choose a current root for stroke {child.index + 1}.")
        root(main, child, options[max(stroke.root, 0)])
        yield child


def perimeter(part, stroke):
    dist, ids = cKDTree(stroke.points).query(part.xyz)
    offsets = np.asarray(stroke.points)[ids] - part.xyz
    x = (offsets * part.side).sum(1)
    radius = np.sqrt(np.maximum(0, (stroke.width / 2)**2 - np.maximum(0, dist**2 - x**2)))
    same = (np.asarray(stroke.normals)[ids] * part.normals).sum(1) > 0.5
    radius = np.minimum(radius, np.min(np.asarray(stroke.widths)[ids], axis=1))
    hit = reaches_edge(part.width, x - radius, x + radius, stroke.mode)
    return same & hit & (radius > 0), x, radius


def reaches_edge(widths, lower, upper, mode):
    lo, hi = widths.T
    if mode == "add":
        reaches = (lower <= hi) & (upper >= lo)
        changes = (lower < lo - 1e-10) | (upper > hi + 1e-10)
        return reaches & changes
    return (lower < hi - 1e-10) & (upper > lo + 1e-10)


def outline(part, stroke):
    hit, x, radius = perimeter(part, stroke)
    if stroke.stations:
        hit &= cKDTree(stroke.stations).query(part.xyz)[0] < 1e-8
    lo, hi = part.width.T
    if stroke.mode == "add":
        lo[hit], hi[hit] = np.minimum(lo, x - radius)[hit], np.maximum(hi, x + radius)[hit]
    else:
        erase(part, hit, x, radius)


def erase(part, hit, x, radius):
    lo, hi = part.width.T
    if np.any(hit & (x - radius > lo) & (x + radius < hi)):
        raise ValueError("Erase from the perimeter. Interior holes cannot form an open loft.")
    left = hit & (x - radius <= lo)
    right = hit & (x + radius >= hi)
    lo[left], hi[right] = (x + radius)[left], (x - radius)[right]
    valid = np.flatnonzero(hi - lo > 1e-9)
    if len(valid) < 2 or np.any(np.diff(valid) != 1):
        raise ValueError(f"Reconnect the erased area of stroke {part.index + 1}.")
    for name in ("xyz", "normals", "width", "tangent", "side", "flow"):
        setattr(part, name, getattr(part, name)[valid])


def refine(part, strokes):
    for stroke in strokes:
        if stroke.sheet != part.sheet:
            continue
        if stroke.mode in ("add", "erase"):
            outline(part, stroke)
        elif stroke.mode == "clearance":
            part.height.append(stroke)
    if np.any(np.ptp(part.width, axis=1) < 1e-9):
        raise ValueError(f"Move stroke {part.index + 1} onto the visible guide.")
    return part


def resolve(strokes):
    main, todo = directional(strokes)
    refine(main, strokes)
    children = [refine(child, strokes) for child in branches(main, todo)]
    return [main, *children]
