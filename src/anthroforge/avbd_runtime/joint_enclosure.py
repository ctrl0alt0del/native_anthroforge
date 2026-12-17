"""Prepare two local extrusions on one accepted parent and share a warm AVBD solve."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from . import mirror_patches, root_seed, worker
from .parallelism import workers


def prepare(temp, run, index, first):
    local = worker.module("local_skin_stage")
    stage = temp / str(index)
    stage.mkdir()
    active = [*run.meshes[:first], run.meshes[index]]
    local.write_input(stage / "input.bin", active)
    row = dict(folder=str(stage), wall={})
    density = run.steps[index].patch_remesh_density
    return root_seed.follow_extension(stage, run.stages.parent, active, row, density)


def prepare_pair(stage, run, indices):
    parent = worker.module("bubble_report").arrays(run.stages.parent / "validated")
    with TemporaryDirectory(dir=stage) as temp, ThreadPoolExecutor(max_workers=workers(2)) as pool:
        futures = [pool.submit(prepare, Path(temp), run, i, indices[0]) for i in indices]
        patches = [
            mirror_patches.capture(future.result(), parent, i)
            for i, future in zip(indices, futures, strict=True)
        ]
    return mirror_patches.join(stage / "seed", parent, patches)


def solve(stage, run, indices, process, obstacles):
    local = worker.module("local_skin_stage")
    runner = run.stages
    local.write_input(stage / "input.bin", run.meshes[: indices[-1] + 1])
    local.material_settings(stage / "seed", run.steps[indices[0]].settings)
    fixture = local.stage_fixture(stage, runner.parent, runner.frame, obstacles)
    local.run_solver(stage, stage / "seed", fixture, runner.parent, process)
    return local.validate_stage(stage, fixture, runner.regional)


def apply(run, indices, process):
    start = perf_counter()
    stage = run.root / f".mirror-pair-{indices[0]}-{indices[1]}"
    stage.mkdir()
    origins, generated = prepare_pair(stage, run, indices)
    obstacles = [*run.stages.obstacles, *(run.meshes[i] for i in indices)]
    frames = solve(stage, run, indices, process, obstacles)
    mirror_patches.provenance(stage, run.stages.parent, origins, generated, indices[-1])
    run.stages.parent, run.stages.obstacles = stage, obstacles
    record_group(run, indices, stage, frames, perf_counter() - start, "joint")


def record_group(run, indices, stage, frames, seconds, execution):
    material = worker.module("local_skin_stage").MATERIAL
    for i in indices:
        step = run.steps[i]
        # Each source has a logical stage. Charge the shared solve once, at its checkpoint.
        row = dict(stage=step.name, entity=step.id, folder=str(stage), execution=execution)
        row.update(material=material, frames=0, seconds=0)
        if i == indices[-1]:
            row.update(frames=frames, seconds=seconds)
        run.rows.append(row)
