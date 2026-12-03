"""Compare the next real source addition from the same copied checkpoint in new workers."""

import hashlib
import json
import shutil
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import configure  # noqa: E402

FILES = (
    "latest.bin",
    "faces.bin",
    "edge-metrics.bin",
    "checkpoint-velocity.bin",
    "checkpoint-contacts.bin",
)


def checks(stage):
    folder = stage / "solve/relaxation"
    return {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in FILES}


def audit_result(directory, fixture, start):
    from avbd_runtime import worker

    audit = worker.module("bone_group_audit").run(
        directory / "audit", directory / "solve/relaxation", [fixture / "input.bin"]
    )
    worker.module("bone_group_audit").require_valid(audit)
    return dict(
        seconds=perf_counter() - start,
        hashes=checks(directory),
        audit=audit["bones"],
        transfer=worker.read(directory / "solve/warm-transfer.json"),
    )


def launch(local, directory, fixture, seed):
    directory.mkdir()
    start = perf_counter()
    with local.shared_worker(directory, 0, "follow") as process:
        local.run_solver(directory, seed, fixture, None, process)
    return audit_result(directory, fixture, start)


def reset_fixture(source, out):
    shutil.copytree(source, out)
    path = out / "parent/relaxation"
    (path / "checkpoint-contacts.bin").write_bytes(b"")
    vel = path / "checkpoint-velocity.bin"
    vel.write_bytes(bytes(vel.stat().st_size))


def probe(job, runner, recipe, proc):
    import follow
    from post_solve.portable import export_prefix
    from post_solve.trial import attempt, solve, source_seed

    follow.ordinary(job, [0, 1, 2], runner, recipe.bones, proc)
    first = job / "first"
    first.mkdir()
    attempt(first, runner, recipe.bones, 3, proc, {})
    export_prefix(job, recipe)
    second = job / "second"
    second.mkdir()
    stage, seed = source_seed(second, runner, recipe.bones, 5)
    solve(stage, seed, runner, 5, proc, {})
    return stage, seed


def comparison(stage, seed, local, job):
    fixture = stage / "local-input"
    original = checks(stage)
    warm = launch(local, job / "fresh", fixture, seed)
    reset_fixture(fixture, job / "reset-fixture")
    cold = launch(local, job / "reset", job / "reset-fixture", seed)
    v = read(stage)
    delta = np.linalg.norm(v - read(job / "reset"), axis=1)
    return dict(
        equal={k: x == warm["hashes"][k] for k, x in original.items()},
        warm=warm,
        reset=cold,
        reset_displacement=dict(median=float(np.median(delta)), max=float(delta.max())),
    )


def read(dir):
    return np.fromfile(dir / "solve/relaxation/latest.bin", "<f8").reshape(-1, 3)


def main(rt, capture, out):
    _, worker, runner, recipe = configure(rt, capture)
    out.mkdir()
    local = worker.module("local_skin_stage")
    with local.shared_worker(out, 0, "follow") as proc:
        stage, seed = probe(out, runner, recipe, proc)
    result = comparison(stage, seed, local, out)
    (out / "receipt.json").write_text(json.dumps(result, indent=2))


def from_asset(rt, capture, reference, out):
    _, _, runner, recipe = configure(rt, capture)
    from post_solve.portable import restored_next

    stage = restored_next(runner, recipe, out / "resume.json", out / "next")
    actual, expected = checks(stage), checks(reference / "second/source")
    equal = {key: digest == expected[key] for key, digest in actual.items()}
    record = dict(equal=equal, hashes=actual)
    (out / "receipt.json").write_text(json.dumps(record, indent=2))
    if not all(equal.values()):
        raise ValueError("Restored application asset changed the next solver step")


if __name__ == "__main__":
    handler = from_asset if len(sys.argv) == 5 else main
    handler(*map(Path, sys.argv[1:]))
