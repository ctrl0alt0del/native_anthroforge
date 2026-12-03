"""Reuse the already prepared source when a reservation fails before AVBD."""

import follow
import patches

from .trial import mesh, solve


def prepare(job, indices, runner, steps):
    a, b = indices
    parent = mesh(runner.parent / "validated")
    target = follow.prepare(job, runner.meshes, b, a, runner.parent, steps[b].settings)
    return parent, [
        patches.capture(job / "source/seed", parent, a),
        patches.capture(target, parent, b),
    ]


def join(job, indices, runner, steps, proc):
    parent, edits = prepare(job, indices, runner, steps)
    out = job / "joined-reuse"
    out.mkdir()
    origins, generated = patches.join(out / "seed", parent, edits)
    bones = runner.meshes[: indices[-1] + 1]
    count = follow.solve_joint(out, runner, bones, proc, steps[indices[0]].settings)
    patches.provenance(out, runner.parent, origins, generated, indices[-1])
    runner.parent, runner.obstacles = out, bones.copy()
    return "fallback-prepared-joint", count, ""


def run(job, indices, runner, steps, proc, rec):
    try:
        return join(job, indices, runner, steps, proc)
    except patches.IncompatiblePatches as error:
        rec["join_conflict"] = str(error)
    i = indices[0]
    runner.obstacles = runner.meshes[: i + 1].copy()
    source = job / "source"
    rec["source_frames"] = solve(source, source / "seed", runner, i, proc, rec)
    runner.parent = source
    second = follow.ordinary(job, [i + 1], runner, steps, proc)
    return "fallback-prepared-serial", rec["source_frames"] + second, ""
