"""Exercise the application's enclosure checkpoint format at both physical pair boundaries."""

import os
from types import SimpleNamespace

from avbd_runtime import enclosures, worker


def complete_files(stage, frame, frames):
    inputs = stage / "local-input"
    inputs.mkdir()
    os.link(stage / "input.bin", inputs / "input.bin")
    os.link(frame, inputs / "frame.bin")
    state = dict(valid=True, frames=frames, converged=None, method="audited_post_solve_copy")
    worker.write(stage / "solve/relaxation/acceptance.json", state)


def export_prefix(job, recipe):
    paths = [job / f"bone-{i}" for i in range(3)] + [job / "first/source", job / "first/copy"]
    run = SimpleNamespace(rows=[], stages=SimpleNamespace(parent=None))
    for step, path in zip(recipe.bones[: len(paths)], paths, strict=True):
        state = worker.read(path / "solve/relaxation/acceptance.json")
        run.rows.append(dict(stage=step.name, entity=step.id, frames=state["frames"]))
        run.stages.parent = path
        enclosures.checkpoint(run, job)


def restore_prefix(out, recipe, runner, transfer):
    out.mkdir()
    view = SimpleNamespace(
        root=out, steps=recipe.bones, meshes=runner.meshes, stages=runner, rows=[]
    )
    enclosures.restore(view, worker.read(transfer)["ENCLOSURE"])
    if len(view.rows) != 5 or len(runner.obstacles) != 5:
        raise ValueError("Expected an intact five-input prefix from the restored checkpoint")


def restored_next(runner, recipe, transfer, out):
    from post_solve.trial import solve, source_seed

    restore_prefix(out, recipe, runner, transfer)
    stage, seed = source_seed(out, runner, recipe.bones, 5)
    with worker.module("local_skin_stage").shared_worker(out, 5, "follow") as proc:
        solve(stage, seed, runner, 5, proc, {})
    return stage
