"""Use the packaged AVBD whole-mesh auditor before publishing a displaced guide."""

import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np

from anthroforge.native import process

from . import guide_attachment_audit, skin_avbd_runtime
from . import skin_avbd_capture as capture

FAILURES = ("outside", "crossing_faces", "within_clearance_faces", "self", "degenerate_muscle_faces")


def write_tissues(folder: Path, tissues: Any) -> list[str]:
    lines = []
    for i, row in enumerate(tissues):
        file = folder / ("muscle.bin" if i == 0 else f"tissue-{i}.bin")
        faces = row.mesh.array(3)
        capture.write_meshes(file, [(row.mesh.array(0), faces, 0)])
        if i:
            lines.extend((str(i), str(file)))
        else:
            capture.write_meshes(folder / "base.bin", [(row.base, faces, 0)])
    return lines


def write_scene(
    folder: Path, shell: Any, bones: Any, tissues: Any, frame: Any, clearance: float
) -> None:
    shell.array(0).astype("<f8", copy=False).tofile(folder / "latest.bin")
    shell.array(3).astype("<i4", copy=False).tofile(folder / "faces.bin")
    np.asarray((*frame, clearance), dtype="<f8").tofile(folder / "frame.bin")
    capture.write_meshes(folder / "anatomy.bin", bones)
    groups = [str(folder / "anatomy.bin")] * 2 + write_tissues(folder, tissues)
    (folder / "audit-list.txt").write_text("\n".join(groups) + "\n", encoding="utf-8")


def run(
    engine: Any, shell: Any, bones: Any, tissues: Any, frame: Any, clearance: float, cancel: int
) -> Any:
    root, _ = skin_avbd_runtime.installed()
    exe = root / "build/avbd-envelope/cuda-native/af_vcp_clearance_geometry.exe"
    with TemporaryDirectory(prefix="af-guide-audit-") as directory:
        folder = Path(directory)
        write_scene(folder, shell, bones, tissues, frame, clearance)
        args = (str(exe), "batch-audit", str(folder))
        request = process.Request(args, root, folder / "audit.log")
        if process.run(engine, request, cancel):
            detail = request.log.read_text(errors="replace")[-400:]
            raise ValueError("Guide geometry audit failed: " + detail)
        return receipt(folder, tissues, skeletal_report(engine, cancel, folder), shell)


def read(path: Path) -> Any:
    return json.loads((path / "audit.json").read_text())


def skeletal_report(engine: Any, cancel: int, folder: Path) -> Any:
    bones = read(folder / "bones")
    if bones["valid"]:
        return bones
    for name in ("bones", "obstacles"):
        shutil.copyfile(folder / "anatomy.bin", folder / (name + ".bin"))
    return guide_attachment_audit.execute(engine, cancel, folder)["bones"]


class TissueContact(ValueError):
    def __init__(self, tissue, failures, candidate):
        super().__init__(f"VCP {tissue.key} failed the outer-guide audit: {failures}")
        self.candidate = candidate
        self.tissue = tissue
        self.failures = failures


def receipt(folder: Path, tissues: Any, bones: Any, shell=None) -> Any:
    reports = {}
    for i, tissue in enumerate(tissues):
        report = read(folder / f"check-{i}" if i else folder)
        failures = {k: report[k] for k in FAILURES if report[k]}
        if failures:
            raise TissueContact(tissue, failures, shell)
        reports[tissue.key] = report
    return dict(bones=bones, tissues=reports)
