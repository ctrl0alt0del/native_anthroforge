"""One AVBD checkpoint for a set of independently remeshed hull groups."""

import shutil
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from . import (
    batch_contours,
    batch_support,
    chain_bridges,
    hull_patch,
    joint_enclosure,
    root_seed,
    worker,
)


def padded(run, slots, work):
    physical = worker.module("spherical_sequences_trial")
    arrays = worker.module("bubble_report").arrays
    pieces = [run.meshes[i] for i in slots]
    if slots == (0,):
        root_seed.prepare(work, pieces[0], {}, physical)
        physical.call([physical.NATIVE, "hull-seed", work / "raw", work], work, "padding")
        return arrays(work / "hull"), 0
    return child(run, slots, work, pieces)


def child(run, slots, work, pieces):
    local = worker.module("local_skin_stage")
    bone = pieces[0] if len(pieces) == 1 else hull_patch.joined_surface(pieces)
    folder = work / "radius"
    folder.mkdir()
    local.write_input(folder / "input.bin", [bone])
    shutil.copyfile(run.stages.frame, folder / "frame.bin")
    local.geometry.full.child_proposal(work, bone)
    support = slots[0] if len(slots) == 1 else hull_patch.hull_support(folder / "child-hull", pieces, slots)
    return worker.module("bubble_report").arrays(folder / "padded-child"), support


def prepare_hulls(run, node, stage):
    def build(patch):
        with TemporaryDirectory(dir=stage) as temp:
            return padded(run, patch.slots, Path(temp))

    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(build, node.patches))
    return assemble(run, node, values)


def assemble(run, node, values):
    reg = worker.module("regional_solid")
    groups, supports, density = defaultdict(list), {}, {}
    for patch, (geometry, support) in zip(node.patches, values, strict=True):
        solid = reg.seed.solid(*geometry)
        key, = solid.to_mesh64().run_original_id
        if key in supports:
            raise ValueError("Duplicate original hull identity")
        supports[key] = support
        density[key] = max(run.steps[i].patch_remesh_density for i in patch.slots)
        groups[patch.group].append(solid)
    chain_bridges.add(node, values, groups, supports, density)
    return groups, supports, density


def components(solids, density):
    body = worker.module("regional_solid").union(solids)
    parts = body.decompose()
    if not parts or any(p.volume() <= 0 for p in parts):
        raise ValueError("Invalid connected guide component")
    if len(parts) == 1:
        keys = [s.to_mesh64().run_original_id[0] for s in solids]
        yield body, max(density[k] for k in keys)
        return
    for part in parts:
        yield part, max(density[k] for k in part.to_mesh64().run_original_id)


def contours(run, node, stage):
    groups, supports, density = prepare_hulls(run, node, stage)
    bodies, parts, multipliers = [], [], []
    for solids in groups.values():
        for body, multiplier in components(solids, density):
            folder = stage / f"part{len(parts)}"
            folder.mkdir()
            parts.append(batch_contours.remesh(folder, body, node.batch, multiplier, run.quality))
            bodies.append(body)
            multipliers.append(multiplier)
    return parts, bodies, supports, multipliers


def seed(stage, parent, parts):
    reg = worker.module("regional_solid")
    previous = worker.module("bubble_report").arrays(parent / "validated") if parent else None
    if previous:
        parts.insert(0, reg.seed.solid(*previous))
    combined = reg.union(parts)
    if len(combined.decompose()) != 1:
        raise ValueError("Disconnected guide after joining batch. Check the padded hulls and parent.")
    result = reg.geometry(combined)
    folder = stage / "seed"
    reg.seed.save(folder, result)
    indices = ancestry(result, previous)
    worker.module("local_skin_seed").ancestry(folder, *indices)
    return folder


def ancestry(result, previous):
    if previous:
        return worker.module("hand_web_trial").ancestry(*result, *previous)
    return tuple(np.full(len(values), -1, dtype="<i4") for values in result)


def colliders(run, slots):
    for i in slots:
        physical, raw = run.meshes[i], run.raw[i]
        yield physical
        if not all(np.array_equal(a, b) for a, b in zip(physical, raw, strict=True)):
            yield raw


def solve(run, node, stage, process):
    local = worker.module("local_skin_stage")
    audit = worker.module("bone_group_audit")
    active = list(colliders(run, range(node.slots[-1] + 1)))
    local.write_input(stage / "input.bin", active)
    audit.require_valid(audit.run(stage / "screen", stage / "seed", [stage / "input.bin"]))
    local.material_settings(stage / "seed", run.steps[node.slots[0]].settings)
    parent = run.stages.parent
    obstacles = active if parent else [hull_patch.joined_surface(active)]
    fixture = local.stage_fixture(stage, parent, run.stages.frame, obstacles)
    local.run_solver(stage, stage / "seed", fixture, parent, process)
    frames = local.validate_stage(stage, fixture, False)
    run.stages.obstacles = active
    return frames


def apply(run, node, process):
    start = perf_counter()
    stage = run.root / f"batch-{node.slots[0]}"
    stage.mkdir()
    parts, unions, supports, density = contours(run, node, stage)
    seed(stage, run.stages.parent, parts)
    frames = solve(run, node, stage, process)
    report = dict(hulls=len(node.patches), densities=density)
    batch_support.record(stage, run.stages.parent, unions, supports, node.slots[-1], report)
    run.stages.parent = stage
    joint_enclosure.record_group(run, node.slots, stage, frames, perf_counter() - start, "batch")
    run.rows[-1].update(report)
