"""Five prescribed milestones from immutable geometry, with guide-side contact response."""

import ctypes as ct
import os
from functools import lru_cache
from typing import Any

import numpy as np

from . import attachment_executor

MILESTONES = 5
Cancellation = ct.CFUNCTYPE(ct.c_int)


class StepStats(ct.Structure):
    _fields_ = [("peak_pairs", ct.c_uint64), ("retries", ct.c_uint64)]


class ContactRejection(ValueError):
    """The native contact solver rejected this particular trajectory."""


CONTACT_ERRORS = {
    b"Kinetic Facade could not certify the guide transition",
    b"Kinetic Facade broad-phase rechecks did not converge",
    b"Kinetic contact projection did not converge",
    b"Kinetic contact has no initial separating plane",
}


def validate_positions(points: Any, count: int) -> None:
    if points.shape != (count, 3) or points.dtype != np.float64:
        raise ValueError("Guide replay needs one FP64 position per vertex.")
    if not points.flags.c_contiguous or not np.isfinite(points).all():
        raise ValueError("Invalid guide replay coordinates.")


def unique_edges(faces: Any, count: int) -> Any:
    """Each undirected edge once, lower vertex first, in lexicographic order. One int64 code per
    edge makes this a 1-D unique (milestone 4: row-wise unique took 0.3 s on a 37k-vertex guide)."""
    edges = np.sort(np.concatenate([faces[:, [i, (i + 1) % 3]] for i in range(3)]), axis=1)
    codes = np.unique(edges[:, 0].astype(np.int64) * count + edges[:, 1])
    return np.ascontiguousarray(np.stack((codes // count, codes % count), axis=1), np.int32)


@lru_cache(maxsize=2)
def kernel(backend: str) -> Any:
    library = attachment_executor.library(backend)
    function = library.af_kinetic_step_checked
    layout = [ct.c_int] * 4 + [ct.c_void_p] * 4
    function.argtypes = [*layout, ct.c_int, Cancellation, ct.POINTER(StepStats)]
    function.restype = ct.c_char_p
    return function


class Facade:
    def __init__(self, guides: int, faces: Any, count: int, cancel: Any) -> None:
        if not 0 < guides <= count < 2**31 or faces.shape[1:] != (3,):
            raise ValueError("Invalid Kinetic Facade mesh dimensions.")
        if not len(faces) or faces.min() < 0 or faces.max() >= count:
            raise ValueError("Invalid Kinetic Facade triangle index.")
        self.faces = np.array(faces, dtype=np.int32, order="C", copy=True)
        self.edges = unique_edges(self.faces, count)
        self.faces.flags.writeable = self.edges.flags.writeable = False
        self.guides, self.count, self.cancel = guides, count, cancel
        self.stats = StepStats()
        self.apply = kernel(os.environ.get("ANTHROFORGE_ATTACHMENT_BACKEND", "cuda"))

    def _prepare(self, before: Any, after: Any) -> None:
        self.stats = StepStats()
        if self.cancel.is_set():
            raise ValueError("Guide contact replay cancelled.")
        for points in (before, after):
            validate_positions(points, self.count)

    def step(self, before: Any, after: Any, verify: bool = False) -> None:
        self._prepare(before, after)
        if np.array_equal(before, after):
            return
        self._solve(before, after, verify)

    def _solve(self, before: Any, after: Any, verify: bool) -> None:
        arrays = (self.faces, self.edges, before, after)
        error = self.apply(
            self.count, self.guides, len(self.faces), len(self.edges),
            *(a.ctypes.data for a in arrays), int(verify),
            Cancellation(self.cancel.is_set), ct.byref(self.stats),
        )
        if error in CONTACT_ERRORS:
            raise ContactRejection(error.decode())
        if error:
            raise ValueError(error.decode())

    def replay(self, start: Any, target: Any) -> Any:
        self._prepare(start, target)
        same_bones = np.array_equal(start[self.guides:], target[self.guides:])
        epsilon = 32 * np.finfo(float).eps * max(1.0, np.max(np.abs(start)))
        if same_bones and np.max(np.abs(start[:self.guides] - target[:self.guides])) <= epsilon:
            return start.copy()
        state = start
        for k in range(1, MILESTONES + 1):
            fraction = k / MILESTONES
            trial = target.copy() if k == MILESTONES else start + fraction * (target - start)
            self.step(state, trial)
            state = trial
        return state
