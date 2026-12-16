"""Transport a contact frame and enforce source clearances against the entire checkpoint."""

from dataclasses import replace

import igl
import numpy as np
from scipy.spatial.transform import Rotation

from .model import Pose, Surface, frozen

TOLERANCE = 1.e-6


def intersections(tree, surface, origins, directions):
    """Keep tiny triangles above the ray determinant tolerance. Return distances in metres."""
    factor = 1.e6
    rays = tree.intersect_ray(surface.v, surface.f, origins, directions * factor)
    return [[(face, t * factor, u, v) for face, t, u, v in row] for row in rays]


def unit(rows):
    length = np.linalg.norm(rows, axis=-1, keepdims=True)
    if np.any(length < 1e-12) or not np.isfinite(length).all():
        raise ValueError("Choose a nonzero direction.")
    return rows / length


class Guide:
    def __init__(self, surface):
        self.v, self.f = surface.v, surface.f
        self.tree = igl.AABB()
        self.tree.init(self.v, self.f)
        self.normals = igl.per_vertex_normals(self.v, self.f)
        self.faces = igl.per_face_normals(self.v, self.f, np.zeros(3))

    def closest(self, points):
        q = np.asarray(points, dtype=float).reshape(-1, 3)
        if not np.isfinite(q).all():
            raise ValueError("Use finite guide positions.")
        return self.tree.squared_distance(self.v, self.f, q)

    def frame(self, points):
        _, ids, base = self.closest(points)
        corners = self.f[ids]
        a, b, c = self.v[corners].transpose(1, 0, 2)
        w = igl.barycentric_coordinates(base, a, b, c)
        return base, unit(np.einsum("ij,ijk->ik", w, self.normals[corners]))

    def solve(self, points, gaps):
        base, normal = self.frame(points)
        travel = gaps.copy()
        for _ in range(32):
            nodes = base + normal * travel[:, None]
            squared, ids, hits = self.closest(nodes)
            error = gaps - np.sqrt(squared)
            if np.all(abs(error) <= TOLERANCE):
                self.require_outside(base, nodes, ids, hits, normal, travel)
                return frozen(nodes)
            travel += np.maximum(error, 0.)
            if np.any(travel > 3 * gaps + TOLERANCE):
                break
        raise ValueError("Clearance blocked by a fold. Move the mesh or choose another side.")

    def require_outside(self, base, nodes, ids, hits, normal, travel):
        rays = intersections(self.tree, self, base, normal)
        inward = np.sum((nodes - hits) * self.faces[ids], axis=1) < -TOLERANCE
        for i, row in enumerate(rays):
            if inward[i] or any(TOLERANCE < hit[1] < travel[i] for hit in row):
                raise ValueError(f"Control {i + 1} crosses the checkpoint. Move the mesh.")


def initial(guide, rig):
    v = rig.surface.v
    distances = np.sqrt(guide.closest(v)[0])
    candidates = v[distances <= distances.min() + .001]
    anchor = candidates[np.argmin(np.linalg.norm(candidates - v.mean(axis=0), axis=1))]
    point, normal = guide.frame(anchor)
    return Pose(frozen(anchor), frozen(point[0]), frozen(normal[0]), frozen(np.eye(3)))


def align(before, after):
    axis = np.cross(before, after)
    cosine = np.clip(before @ after, -1, 1)
    if cosine < -1 + 1e-10:
        axis = np.cross(before, np.eye(3)[np.argmin(abs(before))])
        return Rotation.from_rotvec(unit(axis) * np.pi).as_matrix()
    return Rotation.from_quat([*axis, 1 + cosine]).as_matrix()


def move(guide, pose, point):
    origin, normal = guide.frame(np.asarray(point).reshape(3))
    matrix = align(pose.normal, normal[0]) @ pose.rotation
    return replace(pose, origin=frozen(origin[0]), normal=frozen(normal[0]),
                   rotation=frozen(matrix), docked=None)


def change(pose, scale=None, heading=None, flip=False):
    scale = pose.scale if scale is None else float(scale)
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Scale must be a positive number.")
    normal, matrix = pose.normal, pose.rotation
    if flip:
        axis = matrix[:, np.argmin(abs(normal @ matrix))]
        matrix = Rotation.from_rotvec(unit(np.cross(normal, axis)) * np.pi).as_matrix() @ matrix
    if heading is not None:
        matrix = Rotation.from_rotvec(normal * float(heading)).as_matrix() @ matrix
    if not np.isfinite(matrix).all():
        raise ValueError("Choose a finite direction.")
    return replace(pose, scale=scale, rotation=frozen(matrix), docked=None)


def placed(pose, values):
    return (values - pose.anchor) @ pose.rotation.T * pose.scale + pose.origin


def dock(guide, rig, pose):
    return replace(pose, docked=guide.solve(placed(pose, rig.nodes), rig.gaps))


def adjust(guide, rig, pose, index, point):
    if pose.docked is None or not 0 <= index < len(rig.nodes):
        raise ValueError("Dock the mesh and choose a control.")
    nodes = pose.docked.copy()
    nodes[index] = guide.solve(np.asarray(point).reshape(3), rig.gaps[index:index + 1])[0]
    return replace(pose, docked=frozen(nodes))


def fitted(rig, pose):
    v = placed(pose, rig.surface.v)
    if pose.docked is not None:
        v += rig.weights @ (pose.docked - placed(pose, rig.nodes))
    return Surface(frozen(v), rig.surface.f)
