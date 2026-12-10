"""Execute geometry-enclosure strategies with owned, reusable warm material prefixes."""

import os
import shutil
from itertools import groupby
from pathlib import Path
from typing import Any

import numpy as np

from . import coincident_sources, guide_ancestry, joint_enclosure, mirror_pairs, mirror_patches, root_seed, worker

FILES = ("input.bin", "local-input/input.bin", "local-input/frame.bin")
SURFACE = ("latest.bin", "faces.bin")
WARM = (
    *SURFACE,
    "edge-metrics.bin",
    "checkpoint-velocity.bin",
    "checkpoint-contacts.bin",
    "acceptance.json",
)
REUSABLE = (*FILES[1:], *("validated/" + n for n in SURFACE),
            *("solve/relaxation/" + n for n in WARM))


def run(recipe: Any, output: Path, resume: Any, root_vertices: int = 402) -> Any:
    root = output / "bones"
    root.mkdir()
    run = worker.module("skin_bone_run").BoneRun(root, recipe)
    run.coincident = coincident_sources.aliases(run)
    run.stages = root_seed.stages(root, run.meshes, recipe.frame, root_vertices)
    restore(run, resume.get("ENCLOSURE"))
    complete(run, output, worker.read(output.parent / "recipe.json"))
    return run


def complete(run: Any, output: Path, settings: Any) -> None:
    start = len(run.rows)
    remaining = (g for g in mirror_pairs.groups(settings["bones"]) if g[0] >= start)
    for route, groups in groupby(remaining, key=lambda g: run.steps[g[0]].route):
        options(route, settings)
        with worker.module("local_skin_stage").shared_worker(
            run.root, len(run.rows), route
        ) as process:
            for group in groups:
                add_group(run, group, process)
                checkpoint(run, output)
    options(run.steps[-1].route, settings)
    worker.write(run.root / "stages.json", run.rows)


def options(route: str, settings: Any) -> None:
    worker.module("skin_run_settings").options(True, hand=route == "region")
    slots = settings.get("contact_cache_slots", 0)
    if slots:
        os.environ["AF_CONTACT_BATCH_SLOTS"] = str(slots)
    else:
        os.environ.pop("AF_CONTACT_BATCH_SLOTS", None)
    os.environ["AF_TIGHTENING_STOP_MOTION"] = str(settings.get("stop_motion", 0.01))
    os.environ["AF_PARENT_REFINE_QUALITY_PASSES"] = str(settings.get("remesh_quality_passes", 3))


def add_group(run: Any, group: tuple[int, ...], process: Any) -> None:
    reason = ""
    if len(group) == 2 and not any(i in run.coincident for i in group):
        try:
            joint_enclosure.apply(run, group, process)
            return
        except mirror_patches.IncompatiblePatches as error:
            reason = str(error)
    for index in group:
        add_single(run, index, process, reason)


def add_single(run, index, process, reason):
    first = run.coincident.get(index)
    if first is not None and coincident_sources.record(run, index, first, REUSABLE):
        return
    previous = run.stages.parent
    run.add(run.steps[index], process)
    guide_ancestry.record(run.stages.parent, previous, index)
    if reason:
        run.rows[-1].update(execution="serial-pair", reason=reason)


def restore(run: Any, record: Any) -> None:
    if record is None:
        return
    parent = run.root / ".resume"
    shutil.copytree(record["folder"], parent)
    state = record["state"]
    run.rows = [dict(row, folder=str(parent)) for row in state["rows"]]
    run.stages.parent = parent
    run.stages.obstacles = worker.module("capture_clavicle_l3").read_input(
        parent / "local-input/input.bin"
    )
    restore_groups(run)


def restore_groups(run: Any) -> None:
    for step, mesh in zip(run.steps[: len(run.rows)], run.meshes, strict=False):
        if step.route == "region":
            run.stages.regional = True
            run.stages.groups.setdefault(step.family, []).append(
                (mesh, tuple(np.asarray(v) for v in step.joint))
            )


def checkpoint(run: Any, output: Path) -> None:
    parent = run.stages.parent
    names = (guide_ancestry.FILE, "input.bin", *REUSABLE)
    files = {name: parent / name for name in names}
    rows = [{key: value for key, value in row.items() if key != "folder"} for row in run.rows]
    worker.receipt(output, "ENCLOSURE", len(rows) - 1, files, dict(rows=rows))
