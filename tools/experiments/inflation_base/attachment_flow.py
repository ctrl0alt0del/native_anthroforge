"""Experimental tangent fields on already bound, oriented material compartments."""

from dataclasses import dataclass

import igl
import numpy as np
from chart import face_vectors, norm, unit
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve


@dataclass(frozen=True)
class Pair:
    name: str
    faces: tuple[int, ...]
    origin: tuple[int, ...]
    insertion: tuple[int, ...]


@dataclass(frozen=True)
class Ring:
    name: str
    faces: tuple[int, ...]


def straight_span(length, separation):
    """Pennation in radians and projected reach for measured parallel tendon sheets."""
    if not np.isfinite([length, separation]).all() or not 0 <= separation <= length or length == 0:
        raise ValueError('Incompatible straight fascicle and tendon separation')
    ratio = separation / length
    return np.arcsin(ratio), length * np.sqrt((1 - ratio) * (1 + ratio))


@dataclass(frozen=True)
class Field:
    faces: np.ndarray
    owners: tuple[str | None, ...]
    coordinates: np.ndarray
    active: np.ndarray

    def __post_init__(self):
        for array in (self.faces, self.coordinates, self.active):
            array.setflags(write=False)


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


def through(pair, ids, v, f, grad, matrix):
    boundary = {tuple(sorted(edge)) for edge in igl.boundary_facets(f)[0]}
    start = arc_load(pair.origin, ids, v, boundary)
    end = arc_load(pair.insertion, ids, v, boundary)
    if np.any(start * end):
        raise ValueError('Overlapping attachment extents')
    rhs = end - start
    phi = solve_fixed(matrix, rhs, [0], 0.)
    if np.max(abs(matrix @ phi - rhs)) > 1e-8:
        raise ValueError('Unbalanced compartment flux')
    return (grad @ phi).reshape(3, -1).T


def around(v, f, grad, matrix):
    loops = igl.boundary_loop_all(f)
    if len(loops) != 2 or len(v) - len(igl.edges(f)) + len(f) != 0:
        raise ValueError('Circular flow needs an annulus')
    first, second = loops
    fixed = np.r_[first, second]
    values = np.repeat([0., 1.], [len(first), len(second)])
    phi = solve_fixed(matrix, np.zeros(len(v)), fixed, values)
    radial = (grad @ phi).reshape(3, -1).T
    return np.cross(unit(face_vectors(v, f)), radial)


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


def compartment(group, vertices, triangles, thickness):
    ids, local = np.unique(triangles, return_inverse=True)
    f = local.reshape(-1, 3).astype(np.int64)
    v = vertices[ids]
    check_domain(f)
    grad, matrix = operators(v, f, None if thickness is None else thickness[ids])
    if isinstance(group, Pair):
        vectors = through(group, ids, v, f, grad, matrix)
    else:
        vectors = around(v, f, grad, matrix)
    return encode(v, f, vectors)


def assignments(groups, owners):
    names = set()
    for group in groups:
        if not isinstance(group, (Pair, Ring)):
            raise ValueError('Unknown direction constraint')
        if not group.name or group.name in names:
            raise ValueError('Expected unique compartment names')
        names.add(group.name)
        selected = indices(group.faces, len(owners), 'face')
        if any(owners[selected]):
            raise ValueError('Overlapping compartments')
        owners[selected] = group.name
        yield group, selected
    if not names:
        raise ValueError('Missing direction constraints')


def prepare(vertices, faces, groups, thickness=None):
    check_panel(vertices, faces)
    if thickness is not None:
        valid = thickness.shape == (len(vertices),) and np.isfinite(thickness).all()
        if not valid or (thickness < 0).any():
            raise ValueError('Invalid neutral thickness')
    coordinates = np.zeros((len(faces), 2))
    active = np.zeros(len(faces), dtype=bool)
    owners = np.full(len(faces), None, dtype=object)
    for group, rows in assignments(groups, owners):
        coordinates[rows], active[rows] = compartment(group, vertices, faces[rows], thickness)
    return Field(faces.copy(), tuple(owners), coordinates, active)


def transport(field, panel, faces):
    """Lift to a caller-verified material match. Zero rows have no usable axis."""
    if not np.array_equal(faces, field.faces):
        raise ValueError('Changed material indexing')
    check_panel(panel, faces)
    v = np.einsum('nij,nj->ni', edge_basis(panel, faces), field.coordinates)
    if not np.isfinite(v).all() or (norm(v[field.active]) == 0).any():
        raise ValueError('Invalid transported tangent')
    v[field.active] = unit(v[field.active])
    return v
