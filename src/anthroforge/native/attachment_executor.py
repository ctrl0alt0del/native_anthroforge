"""Owned packed buffers shared by CPU and CUDA; completion precedes publication."""

import ctypes as c
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from anthroforge.core.attachment_graph import Gathered

from . import attachment_plans
from .attachment_program import array
from .bridge import library_path


def source_buffers(data: Gathered) -> tuple[Any, Any]:
    for source in data.sources:
        if source.normals is not None and np.shape(source.normals) != np.shape(source.vertices):
            raise ValueError("Smooth frame requires one normal per surface vertex.")
    meshes = [array(block, 3) for s in data.sources for block in (s.vertices, s.normals)
              if block is not None]
    vertices = np.concatenate(meshes) if meshes else array([], 3)
    transforms = [(*np.asarray(s.before).flat, *np.asarray(s.after).flat) for s in data.sources]
    return vertices, array(transforms, 32)


def packed(data: Gathered, plan: Any = None) -> tuple[Any, ...]:
    plan = plan or attachment_plans.acquire(data)
    slots = plan.slots
    matrices = array(list(data.poses.values()), 16)
    vertices, transforms = source_buffers(data)
    status = np.array([int(key in data.failed) for key in slots], dtype=np.int32)
    return matrices, vertices, plan.program.surfaces, transforms, *plan.program.buffers(), status


def path(backend: str) -> Path:
    if backend not in ("cpu", "cuda"):
        raise ValueError("Unknown attachment backend.")
    override = os.environ.get("ANTHROFORGE_ATTACHMENT_LIBRARY_DIR")
    folder = Path(override) if override else library_path().parent
    prefix, suffix = ("", ".dll") if os.name == "nt" else ("lib", ".so")
    return folder / f"{prefix}af_attachment_{backend}{suffix}"


@lru_cache(maxsize=2)
def library(backend: str) -> Any:
    native = c.CDLL(str(path(backend)))
    native.af_attachment_abi.restype = c.c_int
    if native.af_attachment_abi() != 7:
        raise ValueError("Unsupported attachment numerical ABI.")
    native.af_attachment_execute.argtypes = [c.c_int] * 8 + [c.c_void_p] * 14
    native.af_attachment_execute.restype = c.c_int
    if backend == "cuda":
        native.af_attachment_error.restype = c.c_char_p
        attachment_plans.configure(native)
    return native


def execute(data: Gathered, cancel: Any, backend: str | None = None) -> tuple[Any, Any]:
    return evaluate(data, cancel, attachment_plans.acquire(data), backend)


def outputs(data: Gathered, keys: tuple[str, ...], cancel: Any) -> tuple[Any, Any]:
    plan = attachment_plans.acquire(data)
    matrices, status = evaluate(data, cancel, plan)
    indices = np.fromiter((plan.slots[key] for key in keys), dtype=np.intp, count=len(keys))
    return matrices[indices], status[indices]


def evaluate(data: Gathered, cancel: Any, plan: Any, backend: str | None = None) -> tuple[Any, Any]:
    default = "cpu" if attachment_plans.inline_cpu.get() else "cuda"
    backend = backend or os.environ.get("ANTHROFORGE_ATTACHMENT_BACKEND", default)
    buffers = packed(data, plan)
    if cancel.is_set():
        raise ValueError("Attachment execution cancelled.")
    native = library(backend)
    run(plan, native, backend, buffers, counts(buffers))
    if cancel.is_set():
        raise ValueError("Attachment execution cancelled.")
    return buffers[0], buffers[-1]


def counts(buffers: Any) -> tuple[int, ...]:
    tables = tuple(len(buffers[i]) for i in (0, 1, 2, 4, 6, 8))
    return (*tables, len(buffers[10]) - 1, len(buffers[11]))


def run(plan: Any, native: Any, backend: str, buffers: Any, counts: Any) -> None:
    code = (
        plan.execute(native, buffers, counts)
        if backend == "cuda"
        else native.af_attachment_execute(*counts, *(v.ctypes.data for v in buffers))
    )
    if code:
        detail = native.af_attachment_error().decode() if backend == "cuda" else str(code)
        raise ValueError("Attachment execution failed: " + detail)
