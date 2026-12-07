import numpy as np
from igl.predicates import find_intersections

from .geometry import bone_parts
from .patch import pairs


class Contacts:
    def __init__(self, d):
        self.f = d["f"].astype(np.int64)
        sections = list(bone_parts(d))
        points = [b for _, (_, b, f) in sections]
        offsets = np.cumsum([0] + [len(p) for p in points])
        self.points = np.vstack(points)
        shifted = [part[2] + off for (_, part), off in zip(sections, offsets[:-1], strict=True)]
        self.faces = np.vstack(shifted).astype(np.int64)

    def defects(self, x):
        self_ids = pairs(x, self.f)
        _, cross, _ = find_intersections(x, self.f, self.points, self.faces)
        seed = np.unique(self.f[np.r_[self_ids.ravel(), cross[:, 0]]])
        return seed, len(self_ids), len(cross)
