"""Check that welded triangles form one closed fan at each used vertex."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .seams import Declined


def edge_pairs(faces):
    vertices = faces.ravel()
    corners = np.arange(vertices.size).reshape(-1, 3)
    next_corner = np.roll(corners, -1, axis=1).ravel()
    lo = np.minimum(vertices, vertices[next_corner])
    hi = np.maximum(vertices, vertices[next_corner])
    order = np.lexsort((hi, lo))
    first, second = order[::2], order[1::2]
    verify_edges(vertices, next_corner, lo, hi, first, second)
    return np.r_[first, second], np.r_[next_corner[second], next_corner[first]]


def verify_edges(vertices, next_corner, lo, hi, first, second):
    if len(first) != len(second) or not np.array_equal(
        vertices[first], vertices[next_corner[second]]
    ):
        raise Declined("weld has an unpaired or inconsistently wound edge")
    if not np.array_equal(vertices[second], vertices[next_corner[first]]) or np.any(lo == hi):
        raise Declined("weld has an unpaired or collapsed edge")
    if np.any((lo[first[1:]] == lo[first[:-1]]) & (hi[first[1:]] == hi[first[:-1]])):
        raise Declined("weld has a nonmanifold edge")


def check(faces, vertices):
    a, b = edge_pairs(faces)
    graph = coo_matrix((np.ones(len(a), np.uint8), (a, b)), shape=(faces.size, faces.size))
    count = connected_components(graph, directed=False, return_labels=False)
    if count != len(vertices):
        raise Declined("weld has a disconnected vertex fan")
