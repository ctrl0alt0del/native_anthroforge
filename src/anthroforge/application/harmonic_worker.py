"""Run the numerical guide worker with owned arrays and native cancellation."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np

from anthroforge.native import attachment_executor, process


def arguments(operation: str, folder: Path) -> tuple[str, ...]:
    package = Path(__file__).resolve().parents[1]
    worker = package / "harmonic_runtime" / "worker.py"
    bundled = (package / "_runtime" / "build.json").is_file() or "__compiled__" in globals()
    python = worker.parent / "python/python.exe" if bundled else Path(sys.executable)
    return (
        str(python),
        "-I",
        "-B",
        str(worker),
        operation,
        str(folder),
        str(attachment_executor.path("cuda")),
    )


def run(request: Any, operation: str, arrays: Any) -> dict[str, Any]:
    with TemporaryDirectory(prefix="af-harmonic-") as tmp:
        folder = Path(tmp)
        np.savez(folder / "input.npz", **arrays)
        job = process.Request(arguments(operation, folder), folder, folder / "worker.log")
        status = process.run(request.engine, job, request.cancel)
        if status:
            detail = job.log.read_text(errors="replace")[-1600:]
            raise ValueError(f"Harmonic guide {operation} exited with code {status:#x}. {detail}")
        with np.load(folder / "output.npz", allow_pickle=False) as result:
            return dict(result)
