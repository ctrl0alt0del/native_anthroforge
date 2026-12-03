"""Compare frozen full-audit controls with resident full and shadow incremental checks."""

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from environment import OUTPUT, RUNTIME, digest, write_json
from scene_io import tissue_paths

SHIPPED = RUNTIME / "avbd/build/avbd-envelope/cuda-native/af_vcp_clearance_geometry.exe"


def intern(path):
    destination = OUTPUT / "resident-inputs" / (digest(path) + ".bin")
    destination.parent.mkdir(exist_ok=True)
    if not destination.exists():
        shutil.copyfile(path, destination)
    return str(destination)


def prepare(folder):
    started = time.perf_counter()
    tissues = tissue_paths(folder)
    groups = (folder / "audit-list.txt").read_text().splitlines()[:2]
    entries = [f"support-count:{len(tissues)}", *[intern(Path(p)) for p in groups + tissues]]
    (folder / "resident-list.txt").write_text("\n".join(entries) + "\n", encoding="utf-8")
    return time.perf_counter() - started


def call(args):
    started = time.perf_counter()
    environment = dict(os.environ)
    environment.pop("AF_VCP_AUDIT_GRID", None)
    subprocess.run([str(a) for a in args], env=environment, capture_output=True, check=True)
    return time.perf_counter() - started


def baseline(folders):
    return dict(mode="process", wall=[call([SHIPPED, "batch-audit", folder]) for folder in folders])


def jobs(folders, directory):
    path = directory / "shipped-jobs.txt"
    path.write_text("".join(f"batch-audit\n{folder}\n" for folder in folders), encoding="utf-8")
    wall = call([SHIPPED, "jobs", path])
    timings = [
        float(line.split()[1]) for line in Path(str(path) + ".timings").read_text().splitlines()
    ]
    return dict(mode="jobs", wall=wall, times=timings)


def resident(folders, directory, mode):
    path = directory / f"{mode}-jobs.txt"
    outputs = [directory / mode / f"{i:03d}" for i in range(len(folders))]
    path.write_text(
        "".join(f"{source}\n{out}\n" for source, out in zip(folders, outputs, strict=True))
    )
    wall = call([OUTPUT / "resident-audit.exe", mode, path])
    rows = [json.loads((out / "resident.json").read_text()) for out in outputs]
    return dict(mode=mode, wall=wall, rows=rows, outputs=list(map(str, outputs)))


def run_variant(folders, directory, mode):
    if mode == "process":
        return baseline(folders)
    if mode == "jobs":
        return jobs(folders, directory)
    return resident(folders, directory, mode)


def trial(folders, index):
    directory = OUTPUT / "benchmarks" / "query" / f"round-{index}"
    directory.mkdir(parents=True, exist_ok=True)
    modes = ["process", "jobs", "full", "prepared", "incremental"]
    records = []
    for mode in modes[index % 4 :] + modes[: index % 4]:
        result = run_variant(folders, directory, mode)
        records.append(result)
        write_json(directory / "results.json", records)
        print(f"Round {index}: {mode} complete", flush=True)
    return records


def main():
    folders = sorted((OUTPUT / "captures").glob("replay-*/audit-*"))
    preparation = [prepare(folder) for folder in folders]
    write_json(
        OUTPUT / "benchmark-inputs.json",
        dict(folders=list(map(str, folders)), preparation=preparation),
    )
    for index in range(3):
        trial(folders, index)


if __name__ == "__main__":
    main()
