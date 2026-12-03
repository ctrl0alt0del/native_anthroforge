"""Copy a triangular extrusion using its established parent boundary correspondence."""

import numpy as np


def reflect(points, plane):
    origin, normal = np.asarray(plane, dtype=float).reshape(2, 3)
    length = np.linalg.norm(normal)
    if not (length > 0 and np.isfinite(length)):
        raise ValueError("A reflection plane requires a finite nonzero normal.")
    normal = normal / length
    return points - 2 * np.outer((points - origin) @ normal, normal)


def boundary_vertices(faces):
    directed = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    edges, degree = np.unique(np.sort(directed, axis=1), axis=0, return_counts=True)
    if np.any(degree > 2):
        raise ValueError("The canonical patch is nonmanifold.")
    return np.unique(edges[degree == 1])


def attach(parent, patch, boundary, ids, tolerance):
    if len(ids) != len(boundary) or len(set(ids)) != len(ids):
        raise ValueError("The patch needs one distinct parent ID per boundary vertex.")
    if np.any(ids < 0) or np.any(ids >= len(parent)):
        raise ValueError("A seam ID lies outside the parent surface.")
    errors = np.linalg.norm(patch[boundary] - parent[ids], axis=1)
    if not np.all(errors <= tolerance):
        raise ValueError("The incoming boundary does not match the reflected patch.")
    interior = np.ones(len(patch), dtype=bool)
    interior[boundary] = False
    mapping = np.empty(len(patch), dtype=np.int64)
    mapping[boundary] = ids
    mapping[interior] = len(parent) + np.arange(interior.sum())
    return np.vstack((parent, patch[interior])), mapping


def pair(parent, canonical, plane, canonical_ids, partner_ids, tolerance):
    """The caller supplies retained parent faces and seam IDs in boundary-vertex order."""
    vertices, retained = parent
    points, faces = canonical
    boundary = boundary_vertices(faces)
    if not len(boundary):
        raise ValueError("An open canonical patch needs a parent boundary.")
    reflected = reflect(points, plane)
    vertices, first = attach(vertices, points, boundary, np.asarray(canonical_ids), tolerance)
    if np.any(np.asarray(partner_ids) >= len(parent[0])):
        raise ValueError("A reflected seam must refer to the incoming parent.")
    vertices, other = attach(vertices, reflected, boundary, np.asarray(partner_ids), tolerance)
    return vertices, np.vstack((retained, first[faces], other[faces[:, ::-1]]))
