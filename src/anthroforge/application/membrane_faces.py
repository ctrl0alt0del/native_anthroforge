"""Preserve a whole-face drawing in the same material domain as a clipped Membrane."""
import igl
import numpy as np

from anthroforge.core.membranes import BoundaryPoint, DirectMembrane, Route
from anthroforge.native import topology, triangle_material

from . import fiber_trace, guide_correspondence, guide_landmarks, guide_paint


def extract(guide, selection, cancel):
    ids = np.asarray(selection, dtype=np.int64)
    if ids.min() < 0 or ids.max() >= guide.counts[3] or len(np.unique(ids)) != len(ids):
        raise ValueError("Invalid painted guide faces.")
    used, local = np.unique(guide.array(3)[ids], return_inverse=True)
    v = guide.array(0)[used]
    mesh = guide.engine.create_mesh(v, local.ravel(), np.arange(0, local.size+1, 3))
    origins = np.r_[guide.counts[3], ids]
    weights = np.tile(np.eye(3).ravel(), len(ids))
    patch = triangle_material.restore(mesh, origins, weights, cancel)
    return topology.finalize(patch, None, cancel)


def boundary(guide, row, payload, rim, adjacent):
    vertices = [adjacent[int(v)] for v in rim]
    ids, weights = zip(*vertices, strict=True)
    hits = [guide_correspondence.captured(row.stage, guide, payload, guide.array(3)[i], w, row.id)
            for i, w in vertices]
    points = np.array([h.position for h in hits])
    lengths = np.linalg.norm(np.diff(np.vstack((points, points[0])), axis=0), axis=1)
    params = np.r_[0., lengths.cumsum()[:-1]]/lengths.sum()
    generation = guide_correspondence.generation(row.stage)
    route = Route(fiber_trace.domain(guide), generation, ids, weights, tuple(params.tolist()))
    return tuple(BoundaryPoint(h) for h in hits), route


def loops(guide, row, payload, selection):
    faces = guide.array(3)[selection]
    if igl.facet_components(faces)[0] != 1 or not igl.is_vertex_manifold(faces)[np.unique(faces)].all():
        raise ValueError("Draw a single connected manifold footprint.")
    adjacent = {}
    weights = np.eye(3).tolist()
    for i, face in zip(selection, faces, strict=True):
        for corner, vertex in enumerate(face):
            adjacent[int(vertex)] = (int(i), tuple(weights[corner]))
    return [boundary(guide, row, payload, rim, adjacent) for rim in igl.boundary_loop_all(faces)]


def preview(doc, resources, layer, selection, cancel):
    key, guide = guide_landmarks.mesh(doc, resources, layer)
    row = doc.guiding_surface.layer(layer)
    payload = resources.skin[row.stage.data]
    patch = extract(guide, selection, cancel)
    values = loops(guide, row, payload, np.asarray(selection))
    if not values:
        raise ValueError("A footprint needs a boundary.")
    corners = guide.array(3)[selection[0]]
    hit = guide_correspondence.captured(row.stage, guide, payload, corners, [1/3]*3, layer)
    rings, routes = zip(*values, strict=True)
    item = DirectMembrane(name="Membrane", support_layer=layer, guide_interior=hit,
                          loops=rings, routes=routes, face_selection=tuple(map(int, selection)))
    return guide_paint.Preview(key, item, patch)
