"""Whole-shell checks against raw SCPs and their physical minimum-thickness volumes."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np

from anthroforge.native import attachment_executor, process

from . import skeletal_volumes, skin_avbd_capture


class ContainmentError(ValueError):
    """A confirmed depth excess can be corrected and independently audited again."""

    def __init__(self, message, side=0, correctable=False):
        super().__init__(message)
        self.side = side
        self.correctable = correctable


class Fold(ValueError):
    """Pure self-intersection with a complete witness from the skeletal auditor."""

    def __init__(self, message, pairs):
        super().__init__(message)
        self.pairs = pairs


def rejection(folder, name, report, detail):
    message = f"Transported guide failed {name} validation: {detail}"
    if detail["outside"] or detail["crossings"]:
        valid_shell = report.get("closed") and not (detail["self"] or detail["degenerate"])
        excess = detail.get("depth_exceeded") and not detail.get("depth_unresolved")
        return ContainmentError(message, int(name == "obstacles"), bool(valid_shell and excess))
    count = report.get("intersection_pairs", 0)
    path = folder / name / "intersection-pairs.bin"
    if name == "bones" and report.get("closed") and detail["self"] and not detail["degenerate"]:
        if count > 0 and path.is_file() and path.stat().st_size == 8 * count:
            return Fold(message, np.fromfile(path, "<i4").reshape(count, 2))
    return ValueError(message)


def write(folder: Path, request: Any, shell: Any) -> None:
    shell.array(0).astype("<f8").tofile(folder / "latest.bin")
    shell.array(3).astype("<i4").tofile(folder / "faces.bin")
    table = skin_avbd_capture.indexed_surfaces(request.capture)
    volume: Any = skeletal_volumes.source_volume
    raw = [surface_record(points, faces, start) for _, points, faces, start in table.values()]
    physical = [surface_record(*volume(request, record)[1:]) for record in table.values()]
    skin_avbd_capture.write_meshes(folder / "bones.bin", raw)
    skin_avbd_capture.write_meshes(folder / "obstacles.bin", physical)


def surface_record(points: Any, faces: Any, start: int) -> Any:
    # Construction may retain unused control vertices. They are not part of the
    # physical triangle surface and must not become extra enclosure constraints.
    used, indices = np.unique(faces - start, return_inverse=True)
    return points[used], indices.reshape(-1, 3), 0


def receipt(folder: Path) -> dict[str, Any]:
    result = {}
    for name in ("bones", "obstacles"):
        report = json.loads((folder / name / "audit.json").read_text())
        detail = json.loads((folder / name / "validation.json").read_text())
        margin = json.loads((folder / name / "margin.json").read_text())
        detail.update(strict_valid=bool(report["valid"]), **margin)
        if not detail["valid"]:
            raise rejection(folder, name, report, detail)
        result[name] = report | detail
    return result


def execute(engine: Any, cancel: int, folder: Path) -> dict[str, Any]:
    suffix = ".exe" if os.name == "nt" else ""
    executable = attachment_executor.path("cpu").parent / ("af_skeletal_audit" + suffix)
    command = (str(executable), str(folder), "--guide-margin")
    task = process.Request(command, folder, folder / "skeletal-audit.log")
    if process.run(engine, task, cancel):
        raise ValueError("Skeletal audit failed: " + task.log.read_text(errors="replace")[-800:])
    return receipt(folder)


def run(request: Any, shell: Any) -> dict[str, Any]:
    with TemporaryDirectory(prefix="af-skeletal-audit-") as directory:
        folder = Path(directory)
        write(folder, request, shell)
        return execute(request.engine, request.cancel, folder)
