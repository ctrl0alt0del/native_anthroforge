"""Build independent graph controls and surface-distance weights per selected component."""

import igl
import numpy as np
from scipy.linalg import block_diag
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from anthroforge.native import bone_mesh, skeleton
from anthroforge.native.bone_graph import PreparedGraph
from anthroforge.native.mesh import NativeCancellation

from ..graph_editor_graph import RULES, THRESHOLD
from .intake import component
from .model import Rig, Surface, frozen


def build(engine, source, parts, repair=False, cancel=0):
    if not parts or len(set(parts)) != len(parts):
        raise ValueError("Choose one or more distinct parts.")
    pieces = []
    for index in parts:
        if NativeCancellation.event(cancel).is_set():
            raise InterruptedError("Cancelled mesh preparation.")
        mesh, filled = component(engine, source, index, repair)
        pieces.append(prepare(mesh, filled, source.full, cancel))
    return combine(pieces)


def prepare(mesh, filled, full, cancel):
    working, report = bone_mesh.reduce(mesh, cancel=cancel, relative=True)
    if not report.closed_manifold:
        raise ValueError("Reduction did not preserve a closed surface.")
    surface = Surface.read(working)
    v, f = surface.v, surface.f
    raw = skeleton.extract(mesh.engine, v, f, cancel=cancel)
    graph = PreparedGraph(mesh.engine, raw, v, f)
    nodes, lines = handles(graph.build(THRESHOLD, RULES).arrays)
    squared, _, _ = igl.point_mesh_squared_distance(nodes, full.v, full.f)
    if not np.isfinite(squared).all():
        raise ValueError("Could not measure original surface distances.")
    support = frozen(weights(v, f, nodes))
    return Rig(surface, frozen(nodes), lines, frozen(np.sqrt(squared)), support, filled)


def handles(data):
    nodes, lines = list(data["key_points"]), []
    offsets = data["sample_offsets"]
    for i, (a, b) in enumerate(data["branch_keys"]):
        samples = intermediate(data["samples"][offsets[i]:offsets[i + 1]])
        lines.append((int(a), *range(len(nodes), len(nodes) + len(samples)), int(b)))
        nodes.extend(samples)
    if not lines or not np.isfinite(nodes).all():
        raise ValueError("The selected part has no usable graph branches.")
    return np.array(nodes), tuple(lines)


def intermediate(points):
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    if arc[-1] <= 0:
        raise ValueError("Empty graph branch.")
    samples = np.linspace(0, arc[-1], max(1, round(arc[-1] / .045)) + 1)[1:-1]
    return np.column_stack([np.interp(samples, arc, col) for col in points.T])


def weights(v, f, nodes):
    i, j = igl.edges(f).T
    graph = csr_matrix((np.linalg.norm(v[i] - v[j], axis=1), (i, j)), shape=(len(v), len(v)))
    delta, seeds = cKDTree(v).query(nodes)
    distance = dijkstra(graph, indices=seeds, directed=False).T + delta
    support = (distance**2 + .008**2)**-1.5
    if not np.all(support.sum(axis=1) > 0):
        raise ValueError("Disconnected graph support.")
    return support / support.sum(axis=1, keepdims=True)


def combine(parts):
    if len(parts) == 1:
        return parts[0]
    faces, lines, nv, nn = [], [], 0, 0
    for part in parts:
        faces.append(part.surface.f + nv)
        lines.extend(tuple(i + nn for i in line) for line in part.lines)
        nv += len(part.surface.v)
        nn += len(part.nodes)
    surface = Surface(frozen(np.vstack([p.surface.v for p in parts])), frozen(np.vstack(faces)))
    weights = block_diag(*(p.weights for p in parts))
    gaps = np.concatenate([p.gaps for p in parts])
    nodes = np.vstack([p.nodes for p in parts])
    filled = sum(p.filled for p in parts)
    return Rig(surface, frozen(nodes), tuple(lines), frozen(gaps), frozen(weights), filled)
