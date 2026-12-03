"""Retain each physical source and its checkpoint when its obstacle is already present."""

import hashlib
import os
from time import perf_counter

import numpy as np

from . import guide_ancestry, worker


def aliases(run):
    seen, result = {}, {}
    for index, (step, mesh) in enumerate(zip(run.steps, run.meshes, strict=True)):
        if step.route != "follow":
            continue
        key = len(mesh[0]), hashlib.sha256(mesh[1].tobytes(order="C")).digest()
        candidates = seen.setdefault(key, [])
        first = next((i for i in candidates if same_surface(mesh, run.meshes[i])), None)
        if first is not None:
            result[index] = first
        else:
            candidates.append(index)
    return result


def same_surface(a, b):
    scale = np.ptp(a[0], axis=0).max()
    tolerance = 8 * np.finfo(float).eps * scale
    return np.array_equal(a[1], b[1]) and np.max(np.abs(a[0] - b[0])) <= tolerance


def retain_files(previous, folder, files):
    for name in files:
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(previous / name, target)


def record(run, index, original, files):
    started = perf_counter()
    previous, step = run.stages.parent, run.steps[index]
    folder = run.root / (step.name.lower() + "-coincident")
    folder.mkdir()
    worker.module("local_skin_stage").write_input(folder / "input.bin", run.meshes[:index + 1])
    exact = np.array_equal(run.meshes[index][0], run.meshes[original][0])
    if not exact and not admitted(previous, folder):
        return False
    retain_files(previous, folder, files)
    extend_owners(previous, folder, original, index)
    run.stages.parent = folder
    run.rows.append(stage_record(step, folder, started))
    return True


def stage_record(step, folder, started):
    return dict(
        stage=step.name, entity=step.id, folder=str(folder), frames=0, execution="coincident",
        material=worker.module("local_skin_stage").MATERIAL, seconds=perf_counter() - started,
    )


def admitted(previous, folder):
    audit = worker.module("bone_group_audit")
    rows = audit.run(folder / "audit", previous / "validated", [folder / "input.bin"])
    try:
        audit.require_valid(rows)
        return True
    except ValueError:
        return False


def extend_owners(previous, folder, original, index):
    source = np.load(previous / guide_ancestry.FILE, allow_pickle=False)
    owners = np.zeros((len(source), 1 + index // 64), dtype="<u8")
    owners[:, :source.shape[1]] = source
    affected = (source[:, original // 64] & np.uint64(1 << (original % 64))) != 0
    owners[affected, index // 64] |= np.uint64(1 << (index % 64))
    np.save(folder / guide_ancestry.FILE, owners, allow_pickle=False)
