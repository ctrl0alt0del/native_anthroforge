"""Hit test the same lifted paths that are drawn, keeping authored coordinates on the guide."""

from collections import defaultdict

import numpy as np


class Targets:
    def __init__(self, width, lift):
        self.width = width
        self.lift = lift
        self.rows = defaultdict(list)

    def add(self, kind, key, a, b, offset):
        self.rows[kind].append((key, a, b, offset))

    def pointer(self, hit, ray):
        return Pointer(self, np.asarray(hit), ray)


class Pointer:
    def __init__(self, targets, hit, ray):
        self.targets = targets
        self.hit = hit
        self.direction = np.array(ray[3:6], dtype=float)
        self.direction /= max(1e-12, np.linalg.norm(self.direction))
        self.radius = 9 * ray[9] if len(ray) > 9 else targets.width * 1.6

    def project(self, values):
        return values - np.outer(values @ self.direction, self.direction)

    def pick(self, kind, message="", reach=None):
        rows = self.targets.rows[kind]
        radius = reach if reach is not None else self.radius
        if rows:
            keys, a, b, offsets = zip(*rows, strict=True)
            points, distances = self.closest(np.asarray(a), np.asarray(b), np.asarray(offsets))
            index = int(distances.argmin())
            if distances[index] <= radius:
                return keys[index], points[index].tolist()
        if message:
            raise ValueError(message)
        return None

    def closest(self, a, b, offsets):
        start = self.project(a + offsets - self.hit)
        delta = self.project(b - a)
        lengths = np.maximum((delta * delta).sum(axis=1), 1e-20)
        t = np.clip(-(start * delta).sum(axis=1) / lengths, 0., 1.)[:, None]
        points = a + (b - a) * t
        distance = np.linalg.norm(start + delta * t, axis=1)
        depth = (points + offsets - self.hit) @ self.direction
        distance[depth > max(self.radius, self.targets.width) * 2 + self.targets.lift] = np.inf
        return points, distance
