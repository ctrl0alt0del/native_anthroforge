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
    return dict(schema=1, abi=7, cuda="12.8.1", architecture=89, cudart="static", binaries=records)


def copy_runtime(runtime):
    folder = source()
    manifest = receipt(folder)
    target = runtime / "bin"
    target.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copy2(folder / name, target / name)
    (runtime / "attachment-build.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def cuda_toolkit():
    cache = source() / "CMakeCache.txt"
    if cache.is_file():
        for line in cache.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.partition(":")[0] == "CMAKE_CUDA_COMPILER":
                compiler = Path(value)
                if not compiler.is_absolute():
                    raise ValueError(f"Invalid CUDA compiler path in {cache}: {value}")
                return compiler.parent.parent
    return Path(os.environ.get("AF_CUDA_ROOT", ROOT / ".tools/cuda-12.8.1/toolkit"))


def cuda_license():
    override = os.environ.get("AF_CUDA_LICENSE")
    notice = (Path(override) if override else cuda_toolkit() / "LICENSE").resolve()
    if not notice.is_file():
        raise FileNotFoundError(f"Missing NVIDIA CUDA license at {notice}. Restore the matching toolkit notice.")
    return notice


def copy_notices(target):
    shutil.copy2(cuda_license(), target / "NVIDIA-CUDA-LICENSE.txt")


if __name__ == "__main__":
    try:
        print(cuda_license())
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
