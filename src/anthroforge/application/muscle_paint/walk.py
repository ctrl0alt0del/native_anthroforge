"""Connected transverse traces through adjacent guide faces, in scene units."""
from dataclasses import dataclass
from weakref import WeakKeyDictionary

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from anthroforge.native.mesh import NativeCancellation

from .geometry import length, unit


@dataclass(frozen=True)
class Atlas:
    neighbors: np.ndarray
    face_keys: np.ndarray
    order: np.ndarray
    sheets: np.ndarray

    def faces(self, corners):
        keys = face_keys(corners)
        ids = self.order[np.searchsorted(self.face_keys, keys)]
        return ids


_cache = WeakKeyDictionary()


def face_keys(corners):
    ordered = np.sort(np.asarray(corners, dtype=np.int32), axis=1)
    return ordered.view("V12").ravel()


def adjacency(triangles):
    a, b = np.roll(triangles.astype(np.int64), 1, 1), np.roll(triangles, -1, 1)
    edges = (np.minimum(a, b) << 32 | np.maximum(a, b)).ravel()
    order = edges.argsort()
    sorted_edges = edges[order]
    first = np.r_[True, sorted_edges[:-1] != sorted_edges[1:]]
    pairs = first[:-1] & ~first[1:] & np.r_[first[2:], True]
    i = np.flatnonzero(pairs)
    result = np.full(len(edges), -1, dtype=np.int32)
    result[order[i]] = order[i + 1]
    result[order[i + 1]] = order[i]
    return result.reshape(-1, 3)


def components(neighbors):
    i, j = np.where(neighbors >= 0)
    size = len(neighbors)
    links = coo_matrix((np.ones(len(i)), (i, neighbors[i, j] // 3)), shape=(size, size))
    return connected_components(links, directed=False)[1]


def atlas(mesh):
    cached = _cache.get(mesh)
    if cached is None:
        triangles = mesh.array(3)
        keys = face_keys(triangles)
        order = keys.argsort()
        links = adjacency(triangles)
        cached = Atlas(links, keys[order], order, components(links))
        _cache[mesh] = cached
    return cached


def dots(a, b):
    return np.einsum("...i,...i->...", a, b)


def exit_edges(tri, points, directions):
    edges = np.roll(tri, 1, 1) - np.roll(tri, -1, 1)
    normal = np.cross(edges[:, 0], edges[:, 1])
    inward = np.cross(normal[:, None], edges)
    derivative = dots(inward, directions[:, None])
    altitude = dots(inward, points[:, None] - np.roll(tri, -1, 1))
    options = np.full_like(altitude, np.inf)
    np.divide(-altitude, derivative, out=options, where=derivative < -length(inward) * 1e-12)
    edge = options.argmin(axis=1)
    return edge, np.maximum(0., options.min(axis=1))


def crossing(tri, axes):
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    scale = length(normals)[:, None]
    if np.any(scale <= 0):
        raise ValueError("A collapsed face has no transverse direction.")
    return unit(np.cross(normals / scale, axes))


@dataclass
class Wave:
    rows: np.ndarray
    faces: np.ndarray
    positions: np.ndarray
    directions: np.ndarray
    distance: np.ndarray
    axes: np.ndarray


def advance(state, surface, mesh, limits, segments):
    rows, faces = state.rows, state.faces
    vertices, triangles = mesh.array(0), mesh.array(3)
    edge, step = exit_edges(vertices[triangles[faces]], state.positions, state.directions)
    remaining = limits[rows] - state.distance
    end = state.distance + np.minimum(step, remaining)
    points = state.positions + state.directions * (end - state.distance)[:, None]
    segments.append((rows, faces, end, points))
    links = surface.neighbors[faces, edge]
    keep = (step < remaining - 1e-12) & (links >= 0)
    adjacent = links[keep] // 3
    directions = crossing(vertices[triangles[adjacent]], state.axes[keep])
    return Wave(rows[keep], adjacent, points[keep], directions, end[keep], state.axes[keep])


def trace(mesh, starts, corners, axes, limits, cancel):
    surface = atlas(mesh)
    faces = surface.faces(corners)
    side = crossing(mesh.array(0)[corners], axes)
    state = Wave(np.arange(len(starts)), faces, starts, side, np.zeros(len(starts)), axes)
    segments = []
    event = NativeCancellation.event(cancel)
    while len(state.rows):
        if event.is_set():
            raise ValueError("Cancelled guide traversal.")
        state = advance(state, surface, mesh, limits, segments)
        if len(segments) > mesh.counts[3] + 1 or stalled(segments):
            raise ValueError("Ambiguous guide vertex. Move the stroke away from this turn.")
    return pack(starts, segments)


def stalled(segments):
    if len(segments) < 24:
        return False
    previous, current = segments[-24], segments[-1]
    distance = previous[2][np.searchsorted(previous[0], current[0])]
    return np.any(current[2] - distance <= 1e-11)


@dataclass(frozen=True)
class Traces:
    rows: np.ndarray
    faces: np.ndarray
    distance: np.ndarray
    points: np.ndarray
    reach: np.ndarray

    def sample(self, distances):
        stride = self.reach.max() + 1
        axis = self.distance + self.rows * stride
        queries = np.minimum(self.reach, distances) + np.arange(len(self.reach)) * stride
        return np.stack([np.interp(queries, axis, column) for column in self.points.T], -1)


def pack(starts, segments):
    rows, faces, ends, xyz = (np.concatenate(values) for values in zip(*segments, strict=True))
    count = len(starts)
    reach = np.zeros(count)
    np.maximum.at(reach, rows, ends)
    rows = np.r_[np.arange(count), rows]
    order = np.argsort(rows, kind="stable")
    points = np.vstack([starts, xyz])[order]
    distance = np.r_[np.zeros(count), ends][order]
    return Traces(rows[order], np.r_[faces[:count], faces][order], distance, points, reach)
