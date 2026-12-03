"""Release-worker replay for the stored 58-SCP Y-mirror fixture."""

import json
import sys
from pathlib import Path
from time import perf_counter

STUDY = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(STUDY / "paired_avbd"), str(STUDY), str(Path(__file__).resolve().parent)]
from project_study import configure, waves  # noqa: E402


def receipt(path, record):
    with path.open("a") as stream:
        stream.write(json.dumps(record, allow_nan=False) + "\n")


def candidate(job, indices, runner, steps, proc, rec):
    from post_solve.trial import attempt

    parent, obstacles = runner.parent, runner.obstacles.copy()
    try:
        frames = attempt(job, runner, steps, indices[0], proc, rec)
        return "post-copy", frames, ""
    finally:
        if runner.parent == parent:
            runner.obstacles = obstacles


def finish_source(job, indices, runner, steps, proc, rec):
    import follow

    idx = indices[0]
    parent, obstacles = runner.parent, runner.obstacles.copy()
    runner.parent = job / "source"
    runner.obstacles = runner.meshes[: idx + 1].copy()
    try:
        count = follow.ordinary(job, [idx + 1], runner, steps, proc)
        return "fallback-continue", rec["source_frames"] + count, ""
    except (ValueError, RuntimeError) as error:
        rec["continuation_error"] = str(error)
        runner.parent, runner.obstacles = parent, obstacles
        return None


def try_pair(ordinary, job, indices, runner, steps, proc, rec, mode):
    from post_solve.seams import Declined

    try:
        return candidate(job, indices, runner, steps, proc, rec)
    except Declined as error:
        rec["declined"] = str(error)
    return fallback(ordinary, job, indices, runner, steps, proc, rec, mode)


def fallback(ordinary, job, indices, runner, steps, proc, rec, mode):
    if mode == "multi" and "source_frames" not in rec:
        from post_solve import cached

        return cached.run(job, indices, runner, steps, proc, rec)
    if mode in ("reuse", "multi") and "source_frames" in rec:
        continued = finish_source(job, indices, runner, steps, proc, rec)
        if continued:
            return continued
    retry = job / "fallback"
    retry.mkdir()
    mode, frames, reason = ordinary(retry, indices, runner, steps, proc)
    return "fallback-" + mode, frames, reason


def wave_result(ordinary, mode, job, indices, runner, steps, proc, rec):
    from avbd_runtime import worker

    if mode == "joint":
        return ordinary(job, indices, runner, steps, proc)
    if len(indices) == 1:
        result = ordinary(job, indices, runner, steps, proc)
        rec["source_warm"] = worker.read(runner.parent / "solve/warm-transfer.json")
        return result
    return try_pair(ordinary, job, indices, runner, steps, proc, rec, mode)


def run_wave(ordinary, report, mode, job, indices, runner, steps, proc):
    start = perf_counter()
    rec = dict(
        strategy=mode,
        indices=indices,
        incoming_copy=runner.parent is not None and runner.parent.name == "copy",
    )
    result = wave_result(ordinary, mode, job, indices, runner, steps, proc, rec)
    rec.update(mode=result[0], seconds=perf_counter() - start)
    receipt(report, rec)
    return result


def policy(mode, shortlist):
    if mode != "select":
        return lambda indices: mode
    records = (json.loads(line) for line in shortlist.read_text().splitlines())
    admitted = {tuple(r["indices"]) for r in records if r["mode"] == "post-copy"}
    return lambda indices: "multi" if tuple(indices) in admitted else "joint"


def run(rt, folder, out, mode, shortlist=None):
    _, worker, runner, recipe = configure(rt, folder)
    import follow

    out.mkdir()
    settings = worker.read(folder / "recipe.json")
    ordinary = follow.run_wave
    if mode in ("candidate", "reuse", "multi", "select"):
        select = policy(mode, shortlist)
        follow.run_wave = lambda *args: run_wave(
            ordinary, out / "detail.jsonl", select(args[1]), *args
        )
    follow.execute(folder, out, runner, recipe, settings, waves(settings["bones"]))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), sys.argv[4], *map(Path, sys.argv[5:]))
