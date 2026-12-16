"""Resolve, validate and sample branching directions on unoffset guide material."""

from collections import defaultdict
from dataclasses import dataclass, replace

import numpy as np

from anthroforge.core.entities import IDENTITY
from anthroforge.native import point_attachments

from . import membrane_geometry


@dataclass(frozen=True)
class Edge:
    arrow: str
    index: int
    parent: int
    xyz: np.ndarray
    faces: np.ndarray

    def distances(self):
        return np.r_[0., np.linalg.norm(np.diff(self.xyz, axis=0), axis=1).cumsum()]


def edges(guide, arrow, cancel=0):
    for i, parent in enumerate(arrow.parents[1:], 1):
        points = [arrow.hits[k].position for k in (parent, i)]
        path, faces = membrane_geometry.geodesic(guide, points, False, cancel)
        yield Edge(arrow.id, i, parent, path.array()[:, :3].copy(), faces)


def progress(parents, lengths, reverse=False):
    """Each fork inherits the longest remaining length and spends its remainder per arm."""
    remaining = np.zeros(len(parents))
    values = np.zeros(len(parents))
    for child in range(len(parents)-1, 0, -1):
        p = parents[child]
        remaining[p] = max(remaining[p], lengths[child-1] + remaining[child])
    for i, parent in enumerate(parents[1:], 1):
        distance = lengths[i-1]
        if distance <= 0:
            raise ValueError("Arrow nodes cannot coincide.")
        values[i] = values[parent] + (1-values[parent])*distance/(distance+remaining[i])
    return 1-values if reverse else values


def paths(guide, arrow, cancel=0):
    rows = tuple(edges(guide, arrow, cancel))
    u = progress(arrow.parents, [e.distances()[-1] for e in rows], arrow.reversed)
    for edge in rows:
        arc = edge.distances()
        values = u[edge.parent] + (u[edge.index]-u[edge.parent])*arc/arc[-1]
        yield edge.xyz, values


def projected(mesh, points, cancel=0):
    _, records = point_attachments.capture(mesh.engine, [mesh.handle], [IDENTITY], points, cancel=cancel)
    corners = records[:, :3].astype(int)
    weights = records[:, 3:6]
    return np.einsum("ijk,ij->ik", mesh.array(0)[corners], weights), corners, weights


def intersects(a, b, c, d):
    first, other = b-a, d-c
    uv, _, rank, _ = np.linalg.lstsq(np.column_stack((first, -other)), c-a, rcond=1e-10)
    if rank < 2:
        if np.linalg.norm(np.cross(first, c-a)) > 1e-10*np.linalg.norm(first):
            return False
        low, high = sorted([first @ (c-a), first @ (d-a)])
        return high >= 0 and low <= first @ first
    return min(uv) >= -1e-9 and max(uv) <= 1+1e-9 and np.linalg.norm(a+uv[0]*first-c-uv[1]*other) < 1e-8


def boundaries(guide, item):
    segments = defaultdict(list)
    for route in item.routes:
        xyz = membrane_geometry.coordinates(guide, route)
        for i, face in enumerate(route.faces):
            segments[face].append((xyz[i], xyz[(i+1) % len(xyz)]))
    return segments


def conflict(edge, a, b, other, c, d):
    if not intersects(a, b, c, d):
        return False
    if edge.arrow != other.arrow or not {edge.index, edge.parent} & {other.index, other.parent}:
        return True
    for p, q in ((a, b), (b, a)):
        for r, s in ((c, d), (d, c)):
            if np.linalg.norm(p-r) < 1e-9:
                return intersects(p + (q-p)*1e-5, q, r + (s-r)*1e-5, s)
    return True


def inspect_edge(edge, border, previous):
    clipped = False
    for i, face in enumerate(edge.faces):
        a, b = edge.xyz[i:i+2]
        clipped |= any(intersects(a, b, c, d) for c, d in border[face])
        if any(conflict(edge, a, b, *row) for row in previous[face]):
            raise ValueError("Directions cross on the sheet. Start a branch on the shaft.")
    for i, face in enumerate(edge.faces):
        previous[face].append((edge, *edge.xyz[i:i+2]))
    return clipped


def checked(item, guide, mesh, repair=False):
    border, previous = boundaries(guide, item), defaultdict(list)
    arrows = []
    for arrow in item.arrows:
        points = np.asarray([h.position for h in arrow.hits])
        outside = np.linalg.norm(projected(mesh, points)[0]-points, axis=1) > 1e-7
        broken = tuple(e.index for e in edges(guide, arrow)
                       if inspect_edge(e, border, previous) or outside[e.index] or outside[e.parent])
        if not repair and set(broken)-set(arrow.broken):
            raise ValueError("Direction leaves the Membrane or crosses a hole.")
        arrows.append(replace(arrow, broken=broken))
    return replace(item, arrows=tuple(arrows))
