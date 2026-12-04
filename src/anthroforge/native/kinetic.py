"""Five prescribed milestones from immutable geometry, with guide-side contact response."""

import ctypes as ct
import os
from functools import lru_cache
from typing import Any

import numpy as np

from . import attachment_executor


@lru_cache(maxsize=2)
def kernel(backend: str) -> Any:
    library = attachment_executor.library(backend)
    function = library.af_kinetic_step
    function.argtypes = [ct.c_int] * 4 + [ct.c_void_p] * 4 + [ct.c_int]
    function.restype = ct.c_char_p
    return function


class Facade:
    def __init__(self, guides: int, faces: Any, count: int, cancel: Any) -> None:
        if not 0 < guides <= count < 2**31 or faces.shape[1:] != (3,):
            raise ValueError("Invalid Kinetic Facade mesh dimensions.")
        if not len(faces) or faces.min() < 0 or faces.max() >= count:
            raise ValueError("Invalid Kinetic Facade triangle index.")
        self.faces = np.ascontiguousarray(faces, np.int32)
        edges = np.concatenate([self.faces[:, [i, (i + 1) % 3]] for i in range(3)])
        self.edges = np.unique(np.sort(edges, axis=1), axis=0)
        self.guides, self.count, self.cancel = guides, count, cancel
        self.apply = kernel(os.environ.get("ANTHROFORGE_ATTACHMENT_BACKEND", "cuda"))

    def step(self, before: Any, after: Any, verify: bool = False) -> None:
        if self.cancel.is_set():
            raise ValueError("Guide contact replay cancelled.")
        for points in (before, after):
            if points.shape != (self.count, 3) or points.dtype != np.float64:
                raise ValueError("Guide replay needs one FP64 position per vertex.")
            if not points.flags.c_contiguous or not np.isfinite(points).all():
                raise ValueError("Invalid guide replay coordinates.")
        if np.array_equal(before, after):
            return
        arrays = (self.faces, self.edges, before, after)
        error = self.apply(self.count, self.guides, len(self.faces), len(self.edges),
                           *(a.ctypes.data for a in arrays), int(verify))
        if error:
            raise ValueError(error.decode())

    def replay(self, start: Any, target: Any) -> Any:
        same_bones = np.array_equal(start[self.guides:], target[self.guides:])
        epsilon = 32 * np.finfo(float).eps * max(1.0, np.max(np.abs(start)))
        if same_bones and np.max(np.abs(start[:self.guides] - target[:self.guides])) <= epsilon:
            return start.copy()
        state = start
        for k in range(1, 6):
            trial = target.copy() if k == 5 else start + (k / 5) * (target - start)
            self.step(state, trial)
            state = trial
        return state
