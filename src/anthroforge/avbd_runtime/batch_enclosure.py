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
    mixed,
    parallelism,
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

    with ThreadPoolExecutor(max_workers=parallelism.workers(8)) as pool:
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
    jobs = [pair for solids in groups.values() for pair in components(solids, density)]

    def build(i):
        body, multiplier = jobs[i]
        folder = stage / f"part{i}"
        folder.mkdir()
        return batch_contours.remesh(folder, body, node.batch, multiplier, run.quality)

    workers = batch_contours.parallelism(jobs, node.batch)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        # Manifold assigns IDs on construction. Preserve input order for face ancestry.
        parts = [batch_contours.checked_solid(*mesh) for mesh in pool.map(build, range(len(jobs)))]
    return parts, [b for b, _ in jobs], supports, [m for _, m in jobs]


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
    return result, previous


def ancestry(result, previous):
    if not previous:
        return tuple(np.full(len(values), -1, dtype="<i4") for values in result)
    points, faces = result
    old, triangles = previous
    # Normalize the sign of zero before comparing exact coordinate bytes.
    ids = matching_rows(old + 0.0, points + 0.0)
    parents = matching_rows(np.sort(triangles, axis=1), np.sort(ids[faces], axis=1))
    return ids, parents


def matching_rows(parent, current):
    """Match entire rows, preserving the last parent for duplicates and -1 for new rows."""
    if not len(parent):
        return np.full(len(current), -1, dtype="<i4")
    dtype = np.dtype((np.void, parent.shape[1] * parent.itemsize))
    keys = np.ascontiguousarray(parent).view(dtype).ravel()
    query = np.ascontiguousarray(current, dtype=parent.dtype).view(dtype).ravel()
    order = keys.argsort(kind="stable")
    candidates = order[keys[order].searchsorted(query, side="right") - 1]
    return np.where(keys[candidates] == query, candidates, -1).astype("<i4")


def colliders(run, slots):
    for i in slots:
        yield from mixed.inserted(run, i)
        physical, raw = run.meshes[i], run.raw[i]
        yield physical
        if not all(np.array_equal(a, b) for a, b in zip(physical, raw, strict=True)):
            yield raw


def screen(stage):
    audit = worker.module("bone_group_audit")
    audit.require_valid(audit.run(stage / "screen", stage / "seed", [stage / "input.bin"]))


def prepare_stage(run, node, stage, parts):
    result, previous = seed(stage, run.stages.parent, parts)
    local = worker.module("local_skin_stage")
    active = list(colliders(run, range(node.slots[-1] + 1)))
    local.write_input(stage / "input.bin", active)
    with ThreadPoolExecutor(max_workers=1) as pool:
        audit = pool.submit(screen, stage)
        indices = ancestry(result, previous)
        worker.module("local_skin_seed").ancestry(stage / "seed", *indices)
        local.material_settings(stage / "seed", run.steps[node.slots[0]].settings)
        parent = run.stages.parent
        obstacles = active if parent else [hull_patch.joined_surface(active)]
        fixture = local.stage_fixture(stage, parent, run.stages.frame, obstacles)
        audit.result()
    return fixture, active


def solve(run, node, stage, process, parts):
    fixture, active = prepare_stage(run, node, stage, parts)
    local = worker.module("local_skin_stage")
    parent = run.stages.parent
    local.run_solver(stage, stage / "seed", fixture, parent, process)
    frames = local.validate_stage(stage, fixture, False)
    run.stages.obstacles = active
    return frames


def apply(run, node, process):
    start = perf_counter()
    stage = run.root / f"batch-{node.slots[0]}"
    stage.mkdir()
    parts, unions, supports, density = contours(run, node, stage)
    frames = solve(run, node, stage, process, parts)
    report = dict(hulls=len(node.patches), densities=density)
    batch_support.record(stage, run.stages.parent, unions, supports, node.slots[-1], report)
    run.stages.parent = stage
    joint_enclosure.record_group(run, node.slots, stage, frames, perf_counter() - start, "batch")
    run.rows[-1].update(report)
