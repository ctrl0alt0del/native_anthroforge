"""Execute geometry-enclosure strategies with owned, reusable warm material prefixes."""

import csv
import os
import shutil
from itertools import groupby
from pathlib import Path
from typing import Any

import numpy as np

from . import (
    batch_enclosure,
    coincident_sources,
    guide_ancestry,
    hull_patch,
    joint_enclosure,
    mirror_patches,
    mixed,
    root_seed,
    worker,
)
from .build_tree import GuideBuildTree, verify_cursor

FILES = ("input.bin", "local-input/input.bin", "local-input/frame.bin")
SURFACE = ("latest.bin", "faces.bin")
WARM = (
    *SURFACE,
    "edge-metrics.bin",
    "checkpoint-velocity.bin",
    "checkpoint-contacts.bin",
    "acceptance.json",
)
REUSABLE = (guide_ancestry.ORIGINS, *FILES[1:], *("validated/" + n for n in SURFACE),
            *("solve/relaxation/" + n for n in WARM))


def run(recipe: Any, output: Path, resume: Any, root_vertices: int = 402) -> Any:
    settings = worker.read(output.parent / "recipe.json")
    tree = GuideBuildTree.read(settings)
    apply_material(recipe, settings)
    run = initialize(recipe, output, settings, tree, root_vertices)
    record = resume.get("ENCLOSURE")
    cursor = verify_cursor(tree, record["state"], settings["bones"]) if record else 0
    restore(run, record)
    mixed.restore(run, settings, output)
    if record and hasattr(run, "raw"):
        run.stages.obstacles = list(batch_enclosure.colliders(run, range(len(run.rows))))
        run.stages.obstacles.extend(mixed.inserted(run, len(run.rows)))
    complete(run, output, settings, tree, cursor)
    return run


def initialize(recipe, output, settings, tree, root_vertices):
    root = output / "bones"
    root.mkdir()
    run = worker.module("skin_bone_run").BoneRun(root, recipe)
    configure_batch(run, output, settings, tree)
    run.coincident = coincident_sources.aliases(run)
    run.stages = root_seed.stages(root, run.meshes, recipe.frame, root_vertices)
    return run


def apply_material(recipe, settings):
    for step, row in zip(recipe.bones, settings["bones"], strict=True):
        if step.route == "follow" and "material_length_ratio" in row.get("settings", {}):
            step.settings["material_length_ratio"] = row["settings"]["material_length_ratio"]


def configure_batch(run, output, settings, tree):
    if not any(n.batch for n in tree.nodes):
        return
    run.quality = settings["remesh_quality_passes"]
    run.raw = worker.module("capture_clavicle_l3").read_input(output.parent / "raw.bin")
    if len(run.raw) != len(run.meshes):
        raise ValueError("Incomplete physical collider mapping")


def complete(run, output, settings, tree, cursor):
    remaining = enumerate(tree.nodes[cursor:], cursor)
    def policy(pair):
        node = pair[1]
        return run.steps[node.slots[0]].route, (node.batch or {}).get("frames", 0)

    for (route, frames), groups in groupby(remaining, key=policy):
        options(route, settings)
        if frames:
            os.environ.update(AF_TIGHTENING_STOP_MOTION="0", AF_SPATIAL_TRACE_FRAMES=str(frames))
        execute_group(run, output, groups, route)
    options(run.steps[-1].route, settings)
    worker.write(run.root / "stages.json", run.rows)


def execute_group(run, output, groups, route):
    shared = worker.module("local_skin_stage").shared_worker
    with shared(run.root, len(run.rows), route) as process:
        for index, node in groups:
            advance(run, node, process)
            checkpoint(run, output, node.key, index)


def advance(run, node, process):
    try:
        if node.batch:
            batch_enclosure.apply(run, node, process)
        elif len(node.patches) == 1 and len(node.slots) > 1:
            hull_patch.apply(run, node.slots, process)
        elif not node.allow_alias:
            add_single(run, node.slots[0], process, "", False)
        else:
            add_group(run, node.slots, process)
        mixed.audit(run)
        cache_evidence(run)
    except Exception as error:
        worker.write(run.root.parent / "failed-node.json", node.key)
        raise RuntimeError(f"Guide extension {node.key}: {error}") from error


def cache_evidence(run):
    path = run.stages.parent / "solve/relaxation/contact-batches.csv"
    if not path.is_file() or not run.rows[-1].get("frames"):
        return
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if rows:
        fields = ("cache_slots", "estimated_contacts", "contacts", "gpu_peak", "spills", "query_pages")
        run.rows[-1]["cache"] = {key: max(int(row[key]) for row in rows) for key in fields if key in rows[0]}


def options(route: str, settings: Any) -> None:
    worker.module("skin_run_settings").options(True, hand=route == "region")
    os.environ.pop("AF_SPATIAL_TRACE_FRAMES", None)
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


def add_single(run, index, process, reason, allow_alias=True):
    first = run.coincident.get(index) if allow_alias else None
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


def checkpoint(run, output, key, index):
    parent = run.stages.parent
    names = (guide_ancestry.FILE, "input.bin", *REUSABLE)
    files = {name: parent / name for name in names}
    rows = [{key: value for key, value in row.items() if key != "folder"} for row in run.rows]
    state = dict(rows=rows, key=key, completed=index + 1)
    worker.receipt(output, "ENCLOSURE", index, files, state)
