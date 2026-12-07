"""Intersect endpoint bone triangles with the guide's outward face prisms on CUDA."""

import ctypes as ct

import numpy as np
import warp as wp

from .cones import Capture, captured_axes


class Inputs(ct.Structure):
    _fields_ = [
        (k, ct.c_void_p) for k in ("x", "faces", "before", "after", "lo", "hi")
    ]


class Parameters(ct.Structure):
    _fields_ = (
        [("inputs", Inputs)]
        + [(k, ct.c_void_p) for k in ("planes", "origins", "normals", "limit", "height")]
        + [(k, ct.c_int) for k in ("count", "triangles", "leaves", "gate")]
    )


def upload(array, dtype=wp.vec3d):
    return wp.array(np.ascontiguousarray(array), dtype=dtype, device="cuda:0")


def indices(d):
    ranges = d["ranges"]
    return np.concatenate(
        [v + d["faces"][f:end] for (v, f), (_, end) in zip(ranges[:-1], ranges[1:], strict=True)]
    )


class Bump:
    def __init__(self, d, library):
        index = indices(d)
        self.rest = d["x"]
        self.c = Capture(d["x"], d["f"], d["a"][index])
        final, low, high = self.c.refit(d["b"][index])
        self.bounds = [upload(low), upload(high)]
        self.before, self.after = [upload(t.reshape(-1, 3)) for t in (self.c.ref, final)]
        self.faces = upload(self.c.f, wp.vec3i)
        self.origins, self.normals = upload(self.rest[self.c.f[:, 0]]), upload(self.c.fn)
        self.kernel = ct.CDLL(str(library)).af_guide_bump
        self.kernel.argtypes = [Parameters, ct.c_void_p]
        self.kernel.restype = ct.c_int

    def __call__(self, points):
        c = self.c
        c.x = points
        c.fn, c.vn = captured_axes(points, c.f)
        ceiling = 2 * np.linalg.norm(np.roll(points[c.f], 1, axis=1) - points[c.f], axis=2).max(1)
        height = self.heights(ceiling)
        cosine = np.einsum("fij,fj->fi", c.vn[c.f], c.fn)
        step = np.zeros(len(points))
        np.maximum.at(step, c.f, np.where(height > 1e-12, height + c.guard, 0.0)[:, None] / cosine)
        return points + ((self.rest + c.vn * step[:, None]) - self.rest)

    def parameters(self, inputs, extra):
        c = self.c
        return Parameters(
            Inputs(*(a.ptr for a in inputs)),
            *(a.ptr for a in extra),
            len(c.f),
            len(c.ref),
            c.leaves,
            1,
        )

    def heights(self, ceiling):
        c = self.c
        points, planes = upload(c.x), upload(c.side_planes().reshape(-1, 3))
        limit, height = (
            upload(ceiling, wp.float64),
            wp.empty(len(c.f), dtype=wp.float64, device="cuda:0"),
        )
        inputs = [points, self.faces, self.before, self.after, *self.bounds]
        extra = [planes, self.origins, self.normals, limit, height]
        params = self.parameters(inputs, extra)
        if self.kernel(params, wp.get_stream().cuda_stream):
            raise RuntimeError("CUDA guide bump-out failed.")
        return height.numpy()
