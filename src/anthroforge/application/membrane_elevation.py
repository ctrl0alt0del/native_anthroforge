"""Transport displacements through the ordered material triangles, in metres."""

from hashlib import sha256

import numpy as np

from anthroforge.core.membrane_shape import Placement
from anthroforge.native import construction, triangle_material

from . import fiber_trace, guide_correspondence, membrane_field


def binding(doc, source, mesh):
    stage = doc.guiding_surface.layer(source.support_layer).stage
    generation = guide_correspondence.generation(stage)
    parents, weights = triangle_material.arrays(mesh)
    evidence = sha256(parents.astype("<i8").tobytes())
    evidence.update(np.round(weights, 10).astype("<f8").tobytes())
    domain = fiber_trace.domain(mesh)
    return "/".join((source.support_layer, generation, domain, evidence.hexdigest()))


def incident(xyz, faces):
    a, b, c = xyz[faces].transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b-a, c-a), axis=1)
    if not np.isfinite(area).all() or np.any(area <= 1e-18):
        raise ValueError("A placement triangle collapsed.")
    order = np.argsort(area, kind="stable")
    rank = np.full(len(xyz), -1, dtype=int)
    np.maximum.at(rank, faces[order].ravel(), np.arange(len(order)).repeat(3))
    if (rank < 0).any():
        raise ValueError("Unbound footprint vertex.")
    return order[rank]


def frames(xyz, faces, ids):
    if len(ids) != len(xyz) or np.min(ids) < 0 or np.max(ids) >= len(faces):
        raise ValueError("Placement no longer matches the footprint.")
    corners = faces[np.asarray(ids)]
    if not np.any(corners == np.arange(len(xyz))[:, None], axis=1).all():
        raise ValueError("Placement frame lost its material vertex.")
    a, b, c = xyz[corners].transpose(1, 0, 2)
    z = np.cross(b-a, c-a)
    area = np.linalg.norm(z, axis=1)[:, None]
    if not np.isfinite(area).all() or np.any(area <= 1e-18):
        raise ValueError("A placement frame collapsed.")
    normal = z / area
    tangent = (b-a) / np.linalg.norm(b-a, axis=1)[:, None]
    return np.stack((tangent, np.cross(normal, tangent), normal), axis=2), np.sqrt(area / 2)


def rows(values):
    return tuple(map(tuple, values.tolist()))


def encode(key, xyz, faces, displacement, directions=None):
    if displacement.shape != xyz.shape or not np.isfinite(displacement).all():
        raise ValueError("Expected one finite displacement vector per footprint vertex.")
    indices = incident(xyz, faces)
    basis, scale = frames(xyz, faces, indices)
    local = np.einsum("ijk,ij->ik", basis, displacement / scale)
    rays = () if directions is None else rows(np.einsum("ijk,ij->ik", basis, directions))
    return Placement(key, tuple(indices.tolist()), rows(local), rays)


def resolve(key, xyz, faces, placement):
    if key != placement.binding:
        raise ValueError("Rebind the placement to the current footprint before evaluation.")
    basis, scale = frames(xyz, faces, placement.faces)
    delta = scale * np.einsum("ijk,ik->ij", basis, placement.delta)
    rays = np.einsum("ijk,ik->ij", basis, placement.rays) if placement.rays else None
    return xyz + delta, rays


def placed(doc, resources, source, mesh, placement, cancel):
    _, sheet = membrane_field.sheet(doc, resources, source, mesh, cancel)
    key = binding(doc, source, mesh)
    points, _ = resolve(key, sheet.array(0), sheet.array(3), placement)
    return construction.deformed(mesh, points, cancel)
