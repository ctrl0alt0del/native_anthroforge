"""Straight geodesic continuation through triangles on the opposite guide sheet."""

import numpy as np


def unit(vector):
    return vector / np.linalg.norm(vector)


def adjacency(faces):
    corners = np.arange(faces.size).reshape(-1, 3)
    edges = np.sort(np.stack((np.roll(faces, -1, 1), np.roll(faces, -2, 1)), axis=2), axis=2)
    _, groups, counts = np.unique(edges.reshape(-1, 2), axis=0, return_inverse=True, return_counts=True)
    if np.any(counts != 2):
        raise ValueError("Mirrored VCP requires a closed manifold supporting guide.")
    pairs = np.argsort(groups.ravel()).reshape(-1, 2)
    other = np.empty(faces.size, int)
    other[pairs] = pairs[:, ::-1] // 3
    return other[corners]


def gradients(tri):
    a, b = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    normal = np.cross(a, b)
    square = (normal * normal).sum(1)[:, None]
    if np.any(square <= 0):
        raise ValueError("Degenerate face in the guide section.")
    u, v = np.cross(b, normal) / square, np.cross(normal, a) / square
    return np.stack((-u-v, u, v), axis=1)


def heading(vertices, faces, current, edge, next_face, direction):
    corners = faces[current, [(edge+1) % 3, (edge+2) % 3]]
    a, b = vertices[corners]
    along = unit(b-a)
    other = next(c for c in faces[next_face] if c not in corners)
    inward = vertices[other]-a
    across = unit(inward-along*np.dot(along, inward))
    parallel = np.clip(np.dot(direction, along), -1, 1)
    return along*parallel + across*np.sqrt(1-parallel*parallel)


class Rays:
    def __init__(self, mesh, axis, shift):
        self.v, self.f = mesh.array(0), mesh.array(3)
        self.tri = self.v[self.f]
        self.grad, self.adj = gradients(self.tri), adjacency(self.f)
        self.axis, self.shift = axis, shift
        seam = self.tri[:, :, axis] == shift
        self.boundary = np.flatnonzero(seam.sum(1) == 2)
        self.opposite = np.argmin(seam[self.boundary], axis=1)
        self.a = self.tri[self.boundary, (self.opposite+1) % 3]
        self.b = self.tri[self.boundary, (self.opposite+2) % 3]

    def starts(self, foot, side, tolerance):
        edges = self.b - self.a
        length = (edges*edges).sum(1)
        t = np.clip(((foot-self.a)*edges).sum(1)/length, 0, 1)
        on = np.linalg.norm(self.a+t[:, None]*edges-foot, axis=1) <= tolerance
        inside = (self.tri[self.boundary, self.opposite, self.axis]-self.shift)*side > 0
        for i in np.flatnonzero(on & inside):
            face, edge = self.boundary[i], self.opposite[i]
            yield face, unit(self.grad[face, edge])

    def edge_distances(self, face, point, direction):
        weights = self.grad[face] @ (point - self.tri[face, 0]) + [1, 0, 0]
        rate = self.grad[face] @ direction
        return np.divide(-weights, rate, out=np.full(3, np.inf), where=rate < -1e-12)

    def trace(self, face, point, direction, distance, tolerance):
        for _ in range(len(self.f)):
            steps = self.edge_distances(face, point, direction)
            edge = int(np.argmin(steps))
            step = max(0.,steps[edge])
            if distance <= step + tolerance:
                return point+direction*min(step,distance)
            if np.sum(abs(steps-step) < tolerance*1e-4) > 1:
                return None
            point, distance = point+direction*step, distance-step
            nxt = self.adj[face,edge]
            direction = heading(self.v,self.f,face,edge,nxt,direction)
            face = nxt
        return None
