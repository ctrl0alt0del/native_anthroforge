"""Weighted, balanced boundary loads in connected material compartments."""



import igl
import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve

from .studio.chart import face_vectors, norm, unit


def indices(values, size, label):
    ids = np.asarray(values)
    if ids.ndim != 1 or not ids.size or ids.dtype.kind not in 'iu':
        raise ValueError(f'Expected {label} indices')
    if ids.min() < 0 or ids.max() >= size or len(np.unique(ids)) != len(ids):
        raise ValueError(f'Duplicate or invalid {label} index')
    return ids.astype(np.int64)


def check_panel(vertices, faces):
    if vertices.ndim != 2 or vertices.shape[1] != 3 or not np.isfinite(vertices).all():
        raise ValueError('Expected finite 3D panel vertices')
    if faces.ndim != 2 or faces.shape[1] != 3 or not faces.size or faces.dtype.kind not in 'iu':
        raise ValueError('Expected indexed triangles')
    if faces.min() < 0 or faces.max() >= len(vertices):
        raise ValueError('Invalid triangle index')
    longest = norm(vertices[faces] - vertices[np.roll(faces, 1, axis=1)]).max(axis=1)
    area = norm(face_vectors(vertices, faces))
    if not np.isfinite(area).all() or (area <= 1e-12 * longest**2).any():
        raise ValueError('Degenerate panel triangle')


def check_domain(f):
    if not igl.is_edge_manifold(f)[0] or not igl.is_vertex_manifold(f).all():
        raise ValueError('Nonmanifold compartment')
    edges = np.column_stack((f.ravel(), np.roll(f, -1, axis=1).ravel()))
    if len(np.unique(edges, axis=0)) != len(edges):
        raise ValueError('Inconsistent compartment winding')
    if igl.facet_components(f)[0] != 1:
        raise ValueError('Disconnected compartment')


def operators(v, f, thickness):
    grad = igl.grad(v, f)
    weight = igl.doublearea(v, f) / 2
    if thickness is not None:
        h = thickness[f].mean(axis=1)
        if (h <= 0).any():
            raise ValueError('Zero conducting area in compartment')
        weight *= h / h.mean()
    stiffness = grad.T @ diags(np.tile(weight, 3)) @ grad
    return grad, stiffness.tocsr()


def solve_fixed(matrix, rhs, fixed, values):
    phi = np.zeros(len(rhs))
    phi[fixed] = values
    free = np.ones(len(rhs), dtype=bool)
    free[fixed] = False
    if free.any():
        system = matrix[free][:, free]
        phi[free] = spsolve(system, (rhs - matrix @ phi)[free])
    if not np.isfinite(phi).all() or np.any(abs((matrix @ phi - rhs)[free]) > 1e-8):
        raise ValueError('Invalid scalar field or excessive residual')
    return phi


def arc_load(arc, ids, v, boundary):
    nodes = indices(arc, int(ids.max()) + 1, 'attachment')
    if len(nodes) < 2 or not np.isin(nodes, ids).all():
        raise ValueError('Attachment must span an arc of this compartment')
    local = np.searchsorted(ids, nodes)
    edges = np.column_stack((local[:-1], local[1:]))
    if any(tuple(sorted(edge)) not in boundary for edge in edges):
        raise ValueError('Attachment leaves compartment boundary')
    lengths = norm(np.diff(v[local], axis=0))
    weights = np.repeat(lengths / (2 * lengths.sum()), 2)
    return np.bincount(edges.ravel(), weights, minlength=len(v))


def edge_basis(v, f):
    return (v[f[:, 1:]] - v[f[:, :1]]).transpose(0, 2, 1)


def encode(v, f, vectors):
    lengths = norm(vectors)
    if not np.isfinite(lengths).all() or not lengths.max():
        raise ValueError('Missing compartment direction')
    active = lengths > 1e-10 * lengths.max()
    coefficients = np.zeros((len(f), 2))
    inverse = np.linalg.pinv(edge_basis(v, f)[active])
    coefficients[active] = np.einsum('nij,nj->ni', inverse, unit(vectors[active]))
    return coefficients, active
