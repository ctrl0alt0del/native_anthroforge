"""Cut a private query mesh at a plane so every symmetry-curve segment is an edge."""

import numpy as np



def crossing(vertices, values, edges):
    a, b = edges.T
    fraction = values[a] / (values[a] - values[b])
    return vertices[a] + fraction[:, None] * (vertices[b] - vertices[a])


def clip(face, signs, cuts):
    polygon = []
    for a, b in zip(face, np.roll(face, -1), strict=True):
        if signs[a] >= 0:
            polygon.append(a)
        if signs[a] * signs[b] < 0:
            polygon.append(cuts[(min(a, b), max(a, b))])
    return [[polygon[0], p, q] for p, q in zip(polygon[1:-1], polygon[2:], strict=True)]


def half_faces(faces, signs, cuts):
    values = signs[faces]
    regular = faces[np.all(values >= 0, axis=1)]
    mixed = faces[(values.max(1) > 0) & (values.min(1) < 0)]
    triangles = [t for f in mixed for t in clip(f, signs, cuts)]
    return np.vstack((regular, np.asarray(triangles, int).reshape(-1, 3)))


def split(guide, axis, shift):
    v, f = guide.array(0).copy(), guide.array(3)
    h = v[:, axis] - shift
    v[abs(h) <= np.ptp(v, axis=0).max() * 1e-13, axis] = shift
    h = v[:, axis] - shift
    if h.min() >= 0 or h.max() <= 0 or np.any(np.all(h[f] == 0, axis=1)):
        raise ValueError("The mirror plane has no unique crossing curve on this guide.")
    edges = np.sort(np.stack((f, np.roll(f, -1, axis=1)), axis=-1).reshape(-1, 2), axis=1)
    edges = np.unique(edges[h[edges[:, 0]] * h[edges[:, 1]] < 0], axis=0)
    extra = crossing(v, h, edges)
    extra[:, axis] = shift
    cuts = {tuple(edge): len(v) + j for j, edge in enumerate(edges)}
    return np.vstack((v, extra)), [half_faces(f, h * s, cuts) for s in (-1, 1)]


def surface(guide, axis, shift):
    xyz, halves = split(guide, axis, shift)
    faces = np.vstack(halves)
    return guide.engine.create_mesh(xyz, faces.ravel(), np.arange(0, faces.size + 1, 3))
