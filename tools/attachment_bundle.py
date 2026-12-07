"""Package independently built attachment executors with exact binary provenance."""

import hashlib
import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ("af_attachment_cpu.dll", "af_attachment_cuda.dll", "af_skeletal_audit.exe")


def source():
    return Path(os.environ.get("AF_ATTACHMENT_BUILD", ROOT / "build/attachment-cuda")).resolve()


def receipt(folder):
    records = {}
    for name in FILES:
        path = folder / name
        with path.open("rb") as stream:
            records[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return dict(schema=1, abi=6, cuda="12.8.1", architecture=89, cudart="static", binaries=records)


def copy_runtime(runtime):
    folder = source()
    manifest = receipt(folder)
    target = runtime / "bin"
    target.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copy2(folder / name, target / name)
    (runtime / "attachment-build.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def copy_notices(target):
    default = ROOT / ".tools/cuda-12.8.1/toolkit/LICENSE"
    license_path = Path(os.environ.get("AF_CUDA_LICENSE", default))
    shutil.copy2(license_path, target / "NVIDIA-CUDA-LICENSE.txt")
