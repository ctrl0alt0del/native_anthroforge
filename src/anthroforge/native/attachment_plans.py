"""Bounded owned execution plans; callers retain a lease through worker completion."""

import ctypes as c
from collections import OrderedDict
from contextvars import ContextVar
from threading import RLock
from typing import Any

import numpy as np

from . import attachment_sums

_plans: OrderedDict[Any, Any] = OrderedDict()
_lock = RLock()
inline_cpu = ContextVar("inline_cpu", default=False)


def identity(data: Any) -> Any:
    sources = tuple((s.key, s.pose, len(s.vertices), s.normals is not None, s.domain) for s in data.sources)
    consumers = tuple(consumer_identity(r) for r in data.consumers)
    sums = tuple(attachment_sums.identity(r) for r in data.sums)
    return tuple(data.poses), sources, consumers, sums


def consumer_identity(row: Any) -> Any:
    shape = (row.key, row.outputs, row.source, row.response, row.rule, row.follow)
    binding = (row.domain, row.anchor, np.asarray(row.records, dtype=np.float64).tobytes())
    return (*shape, row.offset_transport, *binding)


def acquire(data: Any) -> Any:
    if inline_cpu.get():
        return Plan(data)
    key = identity(data)
    with _lock:
        if key in _plans:
            _plans.move_to_end(key)
            return _plans[key]
    built = Plan(data)
    with _lock:
        plan = _plans.setdefault(key, built)
        _plans.move_to_end(key)
        evicted = _plans.popitem(last=False) if len(_plans) > 4 else None
    del evicted  # A resident CUDA stream must be released outside the cache lock.
    return plan


def clear() -> None:
    with _lock:
        retained = list(_plans.values())
        _plans.clear()
    del retained


class Plan:
    def __init__(self, data: Any) -> None:
        from .attachment_program import compile_plan

        self.resident: Any = None
        self.native: Any = None
        self.slots = {key: i for i, key in enumerate(data.poses)}
        self.program = compile_plan(data, self.slots)
        self.lock = RLock()

    def __del__(self) -> None:
        if self.resident:
            self.native.af_attachment_release(self.resident)

    def execute(self, native: Any, buffers: Any, counts: Any) -> int:
        with self.lock:
            if not self.resident:
                self.native = native
                self.resident = native.af_attachment_prepare(
                    *counts, *(v.ctypes.data for v in buffers)
                )
                if not self.resident:
                    return 1
            return self.evaluate(native, buffers)

    def evaluate(self, native: Any, buffers: Any) -> int:
        code = int(
            native.af_attachment_evaluate(
                self.resident, *(buffers[i].ctypes.data for i in (0, 1, 3, -1))
            )
        )
        if code:
            native.af_attachment_release(self.resident)
            self.resident = None
        return code


def configure(native: Any) -> None:
    native.af_attachment_prepare.argtypes = [c.c_int] * 8 + [c.c_void_p] * 14
    native.af_attachment_prepare.restype = c.c_void_p
    native.af_attachment_evaluate.argtypes = [c.c_void_p] * 5
    native.af_attachment_evaluate.restype = c.c_int
    native.af_attachment_release.argtypes = [c.c_void_p]
    native.af_attachment_release.restype = None
