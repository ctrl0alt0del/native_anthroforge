"""Project a footprint along the front/back axis without nearest-point collapse."""

import numpy as np


def crossing(triangles, point):
    edges = triangles[:, 1:, 1:] - triangles[:, :1, 1:]
    delta = point[1:] - triangles[:, 0, 1:]
    determinant = edges[:, 0, 0] * edges[:, 1, 1] - edges[:, 0, 1] * edges[:, 1, 0]
    valid = np.abs(determinant) > 1e-12
    edges, delta, determinant = edges[valid], delta[valid], determinant[valid]
    u = (delta[:, 0] * edges[:, 1, 1] - delta[:, 1] * edges[:, 1, 0]) / determinant
    v = (edges[:, 0, 0] * delta[:, 1] - edges[:, 0, 1] * delta[:, 0]) / determinant
    weights = np.column_stack((1 - u - v, u, v))
    inside = np.min(weights, axis=1) >= -1e-10
    values = np.einsum("ij,ijk->ik", weights[inside], triangles[valid][inside])
    if not len(values):
        raise ValueError(f"Footprint ray misses the guide: {point.tolist()}")
    return values[np.argmin(values[:, 0]) if point[0] < 0 else np.argmax(values[:, 0])]


def project(session, layer, points):
    stage = session.document.guiding_surface.layer(layer).stage
    mesh = session.resources.meshes[stage.asset].mesh
    triangles = mesh.array(0)[mesh.array(3)]
    return np.asarray([crossing(triangles, point) for point in points])
