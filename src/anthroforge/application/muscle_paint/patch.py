"""Intersect the guide with successive bands of the stroke's coverage texture."""
from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from anthroforge.native.mesh import NativeCancellation

from . import face_union
from .geometry import length, unit
from .neighborhood import nearby
from .walk import atlas, dots


@dataclass(frozen=True)
class Patch:
    points: np.ndarray
    triangles: np.ndarray
    parents: np.ndarray
    barycentric: np.ndarray
    outline: np.ndarray
    ends: np.ndarray
    center: np.ndarray
    open_strip: bool


# Sutherland-Hodgman clipping carries each polygon's parent-face coordinates.
def clip(poly, counts, distance):
    row = np.arange(len(poly))[:, None]
    column = np.arange(poly.shape[1])[None, :]
    previous = (column - 1) % np.maximum(counts[:, None], 1)
    before = distance[row, previous]
    valid = column < counts[:, None]
    inside = (distance >= 0) & valid
    cross = ((before >= 0) != (distance >= 0)) & valid
    offset = np.cumsum(inside.astype(int) + cross, axis=1) - 1
    result = np.zeros((len(poly), 1 + offset.max(initial=0), poly.shape[2]))
    result[np.where(inside)[0], offset[inside]] = poly[inside]
    i, j = np.where(cross)
    t = before[cross] / (before[cross] - distance[cross])
    result[i, offset[cross] - inside[cross]] = mix(poly[i, previous[cross]], poly[cross], t)
    return result, offset[:, -1] + 1


def mix(start, end, t):
    return start + (end - start) * t[..., None]


def clipping_fields(part):
    axes = part.sections.axes
    left, right = part.edges.transpose(1, 0, 2)
    side = unit(right - left)
    planes = np.stack([axes, side, -side], axis=1)
    origins = np.stack([part.xyz, left, right], axis=1)
    return planes, dots(planes, origins)


def candidates(mesh, part, first, stop, complete):
    if complete:
        return np.arange(mesh.counts[3])
    width = np.abs(part.width[first:stop]).max()
    return nearby(mesh, part.xyz[first:stop], width * 1.5)


def slabs(triangles, planes, intercept):
    # Columns after the barycentric triple hold depth and both edge distances per station.
    values = np.einsum("fvc,skc->sfvk", triangles, planes) - intercept[:, None, None]
    depth = values[..., 0]
    intersects = (depth[:-1].max(2) >= 0) & (depth[1:].min(2) <= 0)
    across = values[..., 1:].max(2)
    band, face = np.where(intersects & (np.maximum(across[:-1], across[1:]) >= 0).all(2))
    head, tail = values[band, face], values[band + 1, face]
    coords = np.broadcast_to(np.eye(3), (len(band), 3, 3))
    poly = np.concatenate([coords, head, tail], axis=2)
    poly, size = clip(poly, np.full(len(band), 3), poly[..., 3])
    poly, size = clip(poly, size, -poly[..., 6])
    return band, face, poly, size


def trim(poly, size):
    # Interpolate the mask edges only after cutting on the two shared station planes.
    total = poly[..., 3] - poly[..., 6]
    ratio = np.divide(poly[..., 3], total, out=np.zeros_like(total), where=total > 1e-14)
    edges = mix(poly[..., 4:6], poly[..., 7:9], ratio.clip(0, 1))
    data = np.concatenate([poly[..., :3], edges], axis=2)
    data, size = clip(data, size, data[..., 3])
    data, size = clip(data, size, data[..., 4])
    i, j = np.where(np.arange(1, data.shape[1] - 1) < size[:, None] - 1)
    indices = np.stack([np.zeros_like(j), j + 1, j + 2], axis=1)
    return i, data[i[:, None], indices, :3]


def seeded(keys, stride, trace):
    origins = trace.distance == 0
    seeds, faces = trace.rows[origins], trace.faces[origins]
    related = np.r_[seeds * stride + faces, (seeds - 1) * stride + faces]
    return np.isin(keys, related)


def supported(mesh, bands, parents, sections):
    """Keep only face components reached from each band's centerline."""
    stride = mesh.counts[3] + 1
    keys, inverse = np.unique(bands * stride + parents, return_inverse=True)
    adjacent = atlas(mesh).neighbors[keys % stride] // 3
    neighbors = adjacent + (keys - keys % stride)[:, None]
    found = np.searchsorted(keys, neighbors).clip(max=len(keys) - 1)
    i, j = np.where((adjacent >= 0) & (keys[found] == neighbors))
    graph = coo_matrix((np.ones(len(i)), (i, found[i, j])), shape=(len(keys), len(keys)))
    labels = connected_components(graph, directed=False)[1]
    root = seeded(keys, stride, sections.left)
    return np.isin(labels[inverse], labels[root])


def centerlines(part, points, rows):
    values = []
    for ids in (rows, rows + 1):
        delta = points - part.xyz[ids, None]
        depth = dots(delta, part.sections.axes[ids, None])
        values.append((depth, dots(delta, part.side[ids, None])))
    (start, left), (stop, right) = values
    delta = start - stop
    t = np.divide(start, delta, out=np.zeros_like(start), where=delta > 1e-14)
    return left + (right - left) * t.clip(0, 1)


def center_edges(part, points, rows):
    d = centerlines(part, points, rows)
    before = np.roll(d, 1, 1)
    i, j = np.where((d >= 0) != (before >= 0))
    ratio = d[i, j] / (d[i, j] - before[i, j])
    xyz = mix(points[i, j], points[i, j - 1], ratio)
    return xyz.reshape(-1, 2, 3)


def fragments(mesh, part, fields, first, stop, complete):
    faces = candidates(mesh, part, first, stop, complete)
    tri = mesh.array(0)[mesh.array(3)[faces]]
    planes, intercept = (v[first:stop] for v in fields)
    bands, ids, poly, counts = slabs(tri, planes, intercept)
    take, weights = trim(poly, counts)
    points = weights @ tri[ids[take]]
    a, b, c = points.transpose(1, 0, 2)
    good = length(np.cross(b - a, c - a)) > 1e-18
    parents = faces[ids[take]]
    if good.any():
        good[good] = supported(mesh, first + bands[take[good]], parents[good], part.sections)
    return points[good], parents[good], weights[good], first + bands[take[good]]


def open_strip(points, triangles, pairs, counts):
    # One connected disk is required for a single open loft.
    if counts.max() > 2 or len(points) - len(pairs) + len(triangles) != 1:
        return False
    border = pairs[counts == 1]
    if not len(border) or np.any(np.unique(border, return_counts=True)[1] != 2):
        return False
    graph = coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(points), len(points)))
    return connected_components(graph, directed=False, return_labels=False) == 1


def borders(points, triangles, part):
    edges = np.stack([triangles, np.roll(triangles, 1, axis=1)], axis=2)
    pairs, counts = np.unique(np.sort(edges.reshape(-1, 2), axis=1), axis=0, return_counts=True)
    boundary = points[pairs[counts == 1]]
    ends = np.zeros(len(boundary), dtype=bool)
    for i in (0, -1):
        delta = (boundary - part.xyz[i]) @ part.sections.axes[i]
        ends |= (np.abs(delta) < 1e-9).all(1)
    return boundary[~ends], boundary[ends], open_strip(points, triangles, pairs, counts)


def assemble(mesh, part, pieces, event):
    columns = zip(*pieces, strict=True)
    points, parents, weights, bands = map(np.concatenate, columns)
    if not len(points):
        raise ValueError("The stroke covers no connected guide faces.")
    center = center_edges(part, points, bands)
    parents, weights = face_union.disjoint(parents, weights, bands, event)
    points = weights @ mesh.array(0)[mesh.array(3)[parents]]
    vertices, triangles, valid = weld(points)
    outline, ends, valid_strip = borders(vertices, triangles, part)
    return Patch(vertices, triangles, parents[valid], weights[valid], outline, ends, center,
                 valid_strip)


def weld(points):
    xyz = points.reshape(-1, 3)
    _, index, inverse = np.unique(xyz.round(10), axis=0, return_index=True, return_inverse=True)
    triangles = inverse.reshape(-1, 3)
    valid = (np.diff(np.sort(triangles), axis=1) > 0).all(1)
    if not valid.any():
        raise ValueError("The footprint is below guide precision.")
    used, remap = np.unique(triangles[valid].ravel(), return_inverse=True)
    return xyz[index[used]], remap.reshape(-1, 3), valid


def extract(mesh, part, cancel, *, complete=False):
    fields = clipping_fields(part)
    event = NativeCancellation.event(cancel)
    step = max(1, min(32, 200000 // mesh.counts[3])) if complete else 24
    pieces = []
    for first in range(0, len(part.xyz) - 1, step):
        if event.is_set():
            raise ValueError("Cancelled guide clipping.")
        stop = min(first + step + 1, len(part.xyz))
        pieces.append(fragments(mesh, part, fields, first, stop, complete))
    return assemble(mesh, part, pieces, event)
