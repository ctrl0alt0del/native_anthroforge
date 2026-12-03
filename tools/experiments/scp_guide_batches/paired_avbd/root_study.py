"""Run paired root experiments with native material and contact checkpoint transfer."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from orbits import FLIP, eligible, mesh, write_plan

WARM = (
    "latest.bin",
    "faces.bin",
    "edge-metrics.bin",
    "checkpoint-contacts.bin",
    "checkpoint-velocity.bin",
)
SETTINGS = dict(
    AF_CONTACT_BATCH_SLOTS="2097152",
    AF_CONTACT_PAGE_SLOTS="3000000",
    AF_BONE_LOCAL_PAGE="1",
    AF_BONE_WIDE_KEYS="1",
    AF_BONE_COUNT_SORT="1",
    AF_TIGHTENING_STOP_MOTION="0.01",
    AF_DIAGNOSTIC_SHELL_QUALITY="1",
    AF_REPLAY_BEND_MULTIPLIER="1",
)


def warm_input(dest, initial, prior):
    fixture, seed = dest / "local-input", dest / "seed"
    shutil.copytree(initial / "local-input", fixture)
    target = fixture / "parent/relaxation"
    target.mkdir(parents=True)
    for name in WARM:
        os.link(prior / "relaxation" / name, target / name)
    shutil.copytree(initial / "seed", seed)
    v, f = mesh(target)
    v.tofile(seed / "latest.bin")
    f.tofile(seed / "faces.bin")
    np.arange(len(v), dtype="<i4").tofile(seed / "old-vertices.bin")
    np.arange(len(f), dtype="<i4").tofile(seed / "old-faces.bin")
    np.zeros(len(v), dtype="<i4").tofile(seed / "rest-changed.bin")


def resident(exe, path):
    env = dict(os.environ, **SETTINGS)
    env["AF_STUDY_MIRROR_PLAN"] = str(path)
    proc = subprocess.Popen(
        [exe, "--resident"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        env=env,
    )
    if not proc.stdout.readline().startswith("AF_READY"):
        raise RuntimeError("CUDA worker failed to start.")
    return proc


def request(proc, exe, input_dir, output):
    args = [
        exe.as_posix(),
        "--local-stvk",
        (input_dir / "local-input").as_posix(),
        (input_dir / "seed").as_posix(),
        output.as_posix(),
        "2097152",
        "0",
    ]
    proc.stdin.write("7 " + " ".join(json.dumps(a) for a in args) + "\n")
    proc.stdin.flush()
    return read_reply(proc)


def read_reply(proc):
    for line in proc.stdout:
        if line.startswith("AF_REPLY "):
            result = json.loads(line.removeprefix("AF_REPLY "))
            if result["exit_code"]:
                raise RuntimeError(result["error"])
            return result["job_s"]
    raise RuntimeError("CUDA worker closed during solve.")


def audited(auditor, output, inputs):
    audit = output / "audit"
    audit.mkdir()
    (audit / "bone-groups.txt").write_text(
        f"{output / 'relaxation'}\n{inputs / 'local-input/input.bin'}\n"
    )
    subprocess.run([auditor, "bone-groups", audit], capture_output=True, check=True)
    rows = [
        json.loads((audit / "bones" / name).read_text())
        for name in ("validation.json", "audit.json")
    ]
    return {k: v for row in rows for k, v in row.items() if k != "seconds"}


def metrics(output, partner):
    folder = output / "relaxation"
    v, _ = mesh(folder)
    velocity = np.fromfile(folder / "checkpoint-velocity.bin", "<f8").reshape(-1, 3)[: len(v)]
    transfer = json.loads((output / "warm-transfer.json").read_text())
    stop = json.loads((folder / "motion-stop.json").read_text())
    return dict(
        pair_gap=gap(v, partner),
        velocity_gap=gap(velocity, partner),
        frames=stop["frame"],
        transfer=transfer,
    )


def gap(array, partner):
    return float(np.linalg.norm(array * FLIP - array[partner], axis=1).max())


def sequence(proc, exe, auditor, inputs, folder, plan, modes):
    v, f = mesh(inputs / "seed")
    partner = eligible(v, f, 1e-8)
    if np.any(partner < 0):
        raise ValueError("Root control requires complete reflected connectivity.")
    results = {}
    for trial, mode in enumerate(modes):
        output = folder / f"m{mode}-{trial}"
        write_plan(plan, v, f, partner, mode)
        wall = request(proc, exe, inputs, output)
        state = metrics(output, partner)
        results[output.name] = dict(
            mode=mode, seconds=wall, **state, audit=audited(auditor, output, inputs)
        )
    return results


def warm_cases(proc, exe, auditor, initial, folder, plan):
    results = {}
    for label, mode, which in [("common", 2, 0), ("own-one", 1, 1), ("own-hybrid", 3, 2)]:
        case = folder / label
        warm_input(case, initial, folder / f"m{mode}-{which}")
        modes = [2, 1, 3] if label == "common" else [mode]
        results[label] = sequence(proc, exe, auditor, case, case, plan, modes)
    return results


def run_case(work, exe, auditor, source):
    folder = work / source.name
    folder.mkdir()
    plan = folder / "schedule.txt"
    proc = resident(exe, plan)
    try:
        cold = sequence(proc, exe, auditor, source, folder, plan, [2, 1, 3, 0, 1, 3, 2, 3, 2, 1])
        warm = warm_cases(proc, exe, auditor, source, folder, plan)
    finally:
        proc.stdin.close()
        proc.wait(timeout=30)
    (folder / "results.json").write_text(json.dumps(dict(cold=cold, warm=warm), indent=2))


if __name__ == "__main__":
    work, exe, auditor, *fixtures = map(Path, sys.argv[1:])
    work.mkdir()
    for source in fixtures:
        run_case(work, exe, auditor, source)
