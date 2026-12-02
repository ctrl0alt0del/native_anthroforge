"""Bounded-memory numerical replay with an auditable sequential control."""

import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import patches
from avbd_runtime import enclosures, guide_ancestry, root_seed, worker


def prepare(job, original, index, first, previous, settings):
    local = worker.module("local_skin_stage")
    dest = job / f"prepare-{index}"
    dest.mkdir()
    active = [*original[:first], original[index]]
    local.write_input(dest / "input.bin", active)
    return local.geometry.refined_seed(
        dest, previous, active, settings, dict(folder=str(dest), wall={})
    )


def prepare_all(job, original, indices, previous, steps):
    parent = worker.module("bubble_report").arrays(previous / "validated")
    with ThreadPoolExecutor(max_workers=min(2, len(indices))) as pool:
        pending = [
            pool.submit(prepare, job, original, i, indices[0], previous, steps[i].settings)
            for i in indices
        ]
        edits = [
            patches.capture(future.result(), parent, i)
            for i, future in zip(indices, pending, strict=True)
        ]
    return parent, edits


def solve_joint(stage, runner, obstacles, process, settings):
    local = worker.module("local_skin_stage")
    seed = stage / "seed"
    local.write_input(stage / "input.bin", obstacles)
    local.material_settings(seed, settings)
    fixture = local.stage_fixture(stage, runner.parent, runner.frame, obstacles)
    local.run_solver(stage, seed, fixture, runner.parent, process)
    return local.validate_stage(stage, fixture, False)


def apply_batch(job, indices, runner, process, steps):
    settings = steps[indices[0]].settings
    if any(steps[i].settings != settings for i in indices[1:]):
        raise patches.IncompatiblePatches("The authored stages use different solver settings.")
    parent, edits = prepare_all(job, runner.meshes, indices, runner.parent, steps)
    dest = job / "joint"
    dest.mkdir()
    origins, generated = patches.join(dest / "seed", parent, edits)
    obstacles = runner.meshes[: indices[-1] + 1]
    frames = solve_joint(dest, runner, obstacles, process, settings)
    patches.provenance(dest, runner.parent, origins, generated, indices[-1])
    runner.parent, runner.obstacles = dest, obstacles.copy()
    return frames


def ordinary(job, indices, runner, steps, process):
    runner.root = job
    total = 0
    for i in indices:
        previous = runner.parent
        stage, frames = runner.run(i, steps[i], process)
        guide_ancestry.record(stage, previous, i)
        total += frames
    return total


def run_wave(job, indices, runner, steps, process):
    if len(indices) == 1 or runner.parent is None:
        return "serial", ordinary(job, indices, runner, steps, process), ""
    try:
        return "joint", apply_batch(job, indices, runner, process, steps), ""
    except patches.IncompatiblePatches as error:
        reason = f"{type(error).__name__}: {error}"
    return "sequential-retry", ordinary(job, indices, runner, steps, process), reason


def advance(folder, indices, runner, steps, process):
    work = tempfile.TemporaryDirectory(dir=folder)
    start = perf_counter()
    try:
        mode, frames, reason = run_wave(Path(work.name), indices, runner, steps, process)
        return work, dict(
            indices=indices, mode=mode, frames=frames, seconds=perf_counter() - start, reason=reason
        )
    except BaseException:
        work.cleanup()
        raise


def publish(runner, out, settings):
    shutil.copytree(runner.parent / "validated", out / "accepted")
    shutil.copyfile(runner.parent / guide_ancestry.FILE, out / "accepted" / guide_ancestry.FILE)
    worker.write(out / "sources.json", [s["source"] for s in settings["bones"]])


def execute(folder, out, runner, recipe, settings, waves):
    events, current = [], None
    try:
        with worker.module("local_skin_stage").shared_worker(folder, 0, "follow") as process:
            for indices in waves:
                latest, entry = advance(folder, indices, runner, recipe.bones, process)
                if current:
                    current.cleanup()
                current = latest
                events.append(entry)
                worker.write(out / "follow.json", events)
        publish(runner, out, settings)
    finally:
        if current:
            current.cleanup()


def replay(runtime, folder, out, waves):
    recipe, target = worker.load_recipe(SimpleNamespace(runtime=runtime, folder=folder))
    settings = worker.read(folder / "recipe.json")
    enclosures.options("follow", settings)
    run = worker.module("skin_bone_run").BoneRun(folder, recipe)
    runner = root_seed.stages(folder, run.meshes, recipe.frame, target)
    execute(folder, out, runner, recipe, settings, waves)
