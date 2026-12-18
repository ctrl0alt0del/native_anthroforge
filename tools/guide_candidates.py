"""Upgrade the resident guide solver in a staged copy of the verified guide runtime."""

import hashlib
import json
import os
import shutil
import subprocess
import zipfile
from pathlib import Path
from tempfile import mkdtemp

from avbd_bundle import NATIVE, TOOLS, copy_file, file_records
from avbd_reuse import verify
from guide_runtime import CUDA, SOLVER, compile_solver

PATCH = TOOLS / "avbd_candidates/solver.patch"
PAGE = PATCH.with_name("candidate_page.cuh")


def fingerprint():
    return hashlib.sha256((PATCH.read_text() + PAGE.read_text()).encode()).hexdigest()


def apply_patch(source):
    for line in PATCH.read_text().splitlines():
        if line.startswith("--- a/"):
            path = source / line[6:]
            path.write_text(path.read_text(), newline="\n")
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(source.parent))
    subprocess.run(["git", "apply", "--ignore-space-change", str(PATCH)], cwd=source, env=env, check=True)
    copy_file(PAGE, source / CUDA / PAGE.name)


def prepare(base, work):
    with zipfile.ZipFile(base / "avbd-sources.zip") as archive:
        archive.extractall(work)
    source = work / "avbd"
    apply_patch(source)
    return compile_solver(work, source) / SOLVER


def archive_sources(base, work, target):
    with zipfile.ZipFile(base / "avbd-sources.zip") as original:
        with zipfile.ZipFile(target / "avbd-sources.zip", "w", zipfile.ZIP_DEFLATED) as output:
            for name in original.namelist() + [(Path("avbd") / CUDA / PAGE.name).as_posix()]:
                output.write(work / name, name)


def upgrade(base, parent):
    manifest = json.loads((base / "manifest.json").read_bytes())
    if manifest.get("guide_runtime") != 1:
        raise ValueError("Use a batched guide bundle built by tools/guide_runtime.py.")
    verify(base, manifest)
    if manifest.get("candidate_patch") == fingerprint():
        return base
    if "candidate_patch" in manifest:
        raise ValueError("Supply an unmodified batched guide bundle to update the candidate solver.")
    work = Path(mkdtemp(prefix="guide-", dir=parent))
    solver = prepare(base, work)
    return assemble(base, work, solver, manifest)


def assemble(base, work, solver, manifest):
    target = work / "bundle"
    shutil.copytree(base, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    copy_file(solver, target / NATIVE / SOLVER)
    archive_sources(base, work, target)
    manifest.update(candidate_patch=fingerprint(), files=file_records(target))
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2))
    verify(target, manifest)
    return target
