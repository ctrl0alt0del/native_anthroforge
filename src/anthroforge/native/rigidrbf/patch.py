"""Factor the active part of the rotated gradient energy once per exact mask."""

import igl
import numpy as np
from scipy.sparse import diags, eye
from scipy.sparse.linalg import splu
from scipy.spatial.transform import Rotation

from . import motion


def expand(mask, faces):
    region = mask.copy()
    region[faces[mask[faces].any(1)].ravel()] = True
    return region


def mobility(active, faces):
    blocked = ~active
    fade = np.ones(active.sum())
    for k in range(1, 4):
        mask = expand(blocked, faces)
        r = k / 4
        fade[(mask & ~blocked)[active]] = r * r * (3 - 2 * r)
        blocked = mask
    return fade[:, None]


def aligned_gradients(points, faces, rows, rotation):
    quats = np.zeros((len(points), 4))
    quats[:, 3] = 1.0
    quats[rows] = rotation.as_quat()
    matrices = Rotation.from_quat(motion.aligned_faces(quats[faces])).as_matrix()
    return matrices.transpose(0, 2, 1) - np.eye(3)


class Patch:
    def __init__(self, target, weights, active):
        self.x = target.points
        self.rows = np.flatnonzero(active)
        self.faces = target.faces[active[target.faces].any(1)]
        self.weights = weights[self.rows]
        self.fade = mobility(active, target.faces)
        self.cache = {}
        grad = igl.grad(self.x * 1000.0, self.faces).tocsc()
        self.gradient = grad[:, self.rows]
        self.rest = (grad @ self.x).reshape(3, -1, 3).transpose(1, 0, 2)
        matrix = eye(len(self.rows)) + 3.0 * (self.gradient.T @ self.gradient)
        self.factor = splu(matrix.tocsc(), permc_spec="MMD_AT_PLUS_A")

    def prediction(self, sources, posed, radius, cancel):
        dual = np.zeros((len(sources), 8))
        delta = np.zeros((len(self.rows), 3))
        by_source = self.weights.tocsc()
        for j in np.unique(self.weights.indices):
            cancel()
            x = sources[j].points
            q, t, residual = motion.motion(x, posed[j])
            dual[j] = motion.quat(q, t)
            if residual is not None:
                self.accumulate(delta, by_source, j, x, residual, radius)
        return motion.aligned_blend(self.weights, dual), delta

    def accumulate(self, delta, columns, j, x, residual, radius):
        sl = slice(*columns.indptr[j : j + 2])
        ids = columns.indices[sl]
        if j not in self.cache:
            self.cache[j] = motion.plan(x, self.x[self.rows[ids]], radius)
        offset = motion.interpolate(self.cache[j], residual)
        delta[ids] += columns.data[sl, None] * offset

    def solve(self, sources, posed, radius, cancel):
        dual, delta = self.prediction(sources, posed, radius, cancel)
        neutral = self.x[self.rows]
        displacements = motion.rigid_map(neutral, dual) + delta - neutral
        angles = Rotation.from_quat(dual[:, :4]).as_rotvec() * self.fade
        rotation = Rotation.from_rotvec(angles)
        gradients = aligned_gradients(self.x, self.faces, self.rows, rotation)
        rhs = (self.rest @ gradients).transpose(1, 0, 2).reshape(-1, 3)
        result = self.x.copy()
        weighted = self.fade * displacements + 3 * (self.gradient.T @ rhs)
        result[self.rows] += self.factor.solve(weighted)
        return result, rotation

    def lift(self, target, rotation, hit_faces):
        adjacent = igl.adjacency_matrix(target.faces).tocsr().astype(float)
        smooth = diags(1.0 / adjacent.sum(1).A1) @ adjacent
        normals = igl.per_vertex_normals(self.x, target.faces)
        normal = rotation.apply((smooth @ (smooth @ normals))[self.rows])
        mask = np.zeros(len(self.x))
        mask[self.faces[hit_faces].ravel()] = 1.0
        strength = (smooth @ (smooth @ mask))[self.rows, None]
        return self.factor.solve(0.00055 * strength * normal)

    def size(self):
        arrays = [self.fade, self.faces, self.rows, self.rest]
        arrays.extend((self.weights.data, self.gradient.data))
        memory = sum(a.nbytes for a in arrays) + self.factor.nnz * 16
        for p in self.cache.values():
            memory += p.L[0].nbytes + p.H.nbytes + p.Z.nbytes + p.P.nbytes + 16 * p.B.nnz
        return memory
