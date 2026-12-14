"""Local fairing of a rejected displacement field on a closed, oriented parent guide."""

import numpy as np
from scipy.sparse import coo_matrix

from anthroforge.core.mesh_normals import vertex_normals
from anthroforge.native.mesh import NativeCancellation

RINGS = 4
PASSES = 32
OUTWARD_FRACTION = .25


def adjacency(faces, count):
    # A closed, oriented mesh visits each undirected edge once in either direction.
    source = faces.ravel()
    target = np.roll(faces, 1, axis=1).ravel()
    weights = 1. / np.bincount(source)[source]
    return coo_matrix((weights, (source, target)), shape=(count, count)).tocsr()


def neighborhood(faces, pairs, editable, matrix):
    if not pairs.size or pairs.min() < 0 or pairs.max() >= len(faces):
        raise ValueError("Invalid guide intersection pair.")
    vertices = faces[pairs]
    if not editable[vertices].any(axis=(1, 2)).all():
        raise ValueError("Guide fold outside the editable material support.")
    active = np.zeros_like(editable)
    active[vertices] = True
    for _ in range(RINGS):
        active |= matrix @ active > 0
    return active & editable


def relax(motion, matrix, active, cancel):
    event = NativeCancellation.event(cancel)
    neighbors = matrix[active]
    length = np.linalg.norm(motion[active], axis=1)
    for _ in range(PASSES):
        if event.is_set():
            raise ValueError("Cancelled guide fold repair.")
        smooth = (motion[active] + neighbors @ motion) / 2
        scale = length / np.maximum(1e-12, np.linalg.norm(smooth, axis=1))
        motion[active] = smooth * np.maximum(1., scale[:, None])


def repair(guide, positions, editable, pairs, cancel):
    origin, faces = guide.array(0), guide.array(3)
    matrix = adjacency(faces, len(origin))
    active = neighborhood(faces, pairs, editable, matrix)
    motion = positions - origin
    relax(motion, matrix, active, cancel)
    normals = vertex_normals(origin, faces)[active]
    delta = motion[active]
    floor = OUTWARD_FRACTION * np.linalg.norm(delta, axis=1)
    deficit = floor - np.sum(delta * normals, axis=1)
    positions[active] = origin[active] + delta + normals * np.maximum(0., deficit[:, None])
    return active
