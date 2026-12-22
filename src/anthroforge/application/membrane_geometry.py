"""Trace authored loops on a checkpoint and refine clipped material before inflation."""

import re
from dataclasses import replace

import numpy as np

from anthroforge.core.entities import IDENTITY
from anthroforge.core.membranes import Route
from anthroforge.native import (
    construction,
    guided_charts,
    guided_patches,
    guided_paths,
    tissue_inflation,
    topology,
)

from . import fiber_trace, guide_correspondence, guide_landmarks
from .object_frames import Frames


def geodesic(mesh, positions, closed, cancel=0):
    records = np.zeros((len(positions), 13))
    records[:, :3] = positions
    records[:, 9] = 1
    return guided_paths.trace(mesh, IDENTITY, records, closed, cancel)


def trace(guide, row, generation, cancel):
    path, faces = geodesic(guide, [p.hit.position for p in row], True, cancel)
    records = fiber_trace.records(guide, path, faces, np.eye(4))
    weights = tuple(map(tuple, records[:, 3:6].tolist()))
    params = tuple(path.array(1).reshape(-1).tolist())
    return Route(fiber_trace.domain(guide), generation, tuple(faces.tolist()), weights, params)


def current(doc, resources, item, cancel=0):
    stage = doc.guiding_surface.layer(item.support_layer).stage
    _, guide = guide_landmarks.mesh(doc, resources, item.support_layer)
    generation = guide_correspondence.generation(stage)
    hits = tuple(guide_correspondence.resolve(stage, resources, h, cancel) for h in item.hits())
    resolved = item.rebound(hits)
    if item.routes and all(r.generation == generation and r.domain == fiber_trace.domain(guide) for r in item.routes):
        return replace(resolved, routes=item.routes)
    return routed(guide, resolved, generation, cancel)


def routed(guide, item, generation, cancel):
    routes = tuple(trace(guide, row, generation, cancel) for row in item.loops)
    return replace(item, routes=routes, face_selection=())


def coordinates(guide, route):
    triangles = guide.array(3)[list(route.faces)]
    return np.einsum("ijk,ij->ik", guide.array(0)[triangles], route.weights)


class BoundaryCrossing(ValueError):
    def __init__(self, loops, face):
        super().__init__("Boundary lines cross. Move the boundary points apart in the marked area.")
        self.segments = [(points[i], points[(i + 1) % len(points)]) for points, faces in loops
                         for i in np.flatnonzero(faces == face)]


def clip(guide, item, cancel):
    if item.face_selection and item.routes:
        from .membrane_faces import extract
        return extract(guide, item.face_selection, cancel)
    return clipped_routes(guide, item, cancel)


def clipped_routes(guide, item, cancel):
    loops = [(coordinates(guide, r), np.asarray(r.faces, dtype=np.int32)) for r in item.routes]
    seed = item.guide_interior
    face = guide_correspondence.face_id(guide, seed.corners)
    try:
        patch = guided_patches.clip(guide, loops, face, seed.position, cancel)
    except ValueError as error:
        match = re.search(r"boundary crosses .* on SCP face (\d+)", str(error))
        if not match:
            raise
        raise BoundaryCrossing(loops, int(match[1])) from error
    refined = guided_charts.refine(patch, max(32, item.patch_resolution), cancel)
    return topology.finalize(refined, None, cancel)


def normals(mesh):
    xyz, faces = mesh.array(0), mesh.array(3)
    a, b, c = xyz[faces].transpose(1, 0, 2)
    n = np.zeros_like(xyz)
    np.add.at(n, faces, np.cross(b-a, c-a)[:, None])
    return fiber_trace.unit(n)


def offset(mesh, clearance, cancel):
    if not clearance:
        return mesh
    return construction.deformed(mesh, mesh.array(0) + normals(mesh) * (clearance / 1000), cancel)


def retained_patch(doc, resources, item, cancel):
    from . import membrane_elevation, membrane_field

    result = item.result
    asset = resources.meshes.get(result.asset)
    if not asset or result.authored_revision != item.construction_revision:
        return None
    placements = [t.placement for t in doc.registry.anatomy.values()
                  if getattr(t, "source", None) == item.id and getattr(t, "placement", None)]
    if not placements:
        return None
    key = membrane_elevation.binding(doc, item, asset.mesh)
    if all(p.binding == key for p in placements):
        return membrane_field.sheet(doc, resources, item, asset.mesh, cancel)[1]


def evaluate(doc, resources, item, cancel):
    _, guide = guide_landmarks.mesh(doc, resources, item.support_layer)
    patch = retained_patch(doc, resources, item, cancel)
    if patch is None:
        patch = clip(guide, current(doc, resources, item, cancel), cancel)
    mesh = offset(patch, item.clearance_mm, cancel)
    frame = Frames(guide.engine, doc).resolve(item)
    inverse = construction.matrix(guide.engine, frame, IDENTITY, True)
    return tissue_inflation.source(mesh, inverse, cancel)
