"""Separate resource/lifecycle probes; these timings are excluded from speed comparisons."""

import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psutil
from benchmark import resident
from environment import OUTPUT, write_json
from verify import compare


def job_file(folders, directory):
    directory.mkdir(parents=True, exist_ok=True)
    outputs = [directory / f"{i:03d}" for i in range(len(folders))]
    path = directory / "jobs.txt"
    path.write_text("".join(f"{s}\n{o}\n" for s, o in zip(folders, outputs, strict=True)))
    return path, outputs


def launch(path):
    return subprocess.Popen(
        [str(OUTPUT / "resident-audit.exe"), "incremental", str(path)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def sample(handle, outputs):
    info = handle.memory_info()
    return dict(
        rss=info.rss,
        private=info.private,
        completed=sum((out / "resident.json").exists() for out in outputs),
    )


def monitor(process, outputs):
    handle, samples = psutil.Process(process.pid), []
    while process.poll() is None:
        try:
            samples.append(sample(handle, outputs))
        except psutil.NoSuchProcess:
            break
        time.sleep(0.02)
    if process.returncode:
        raise RuntimeError(process.stderr.read().decode(errors="replace"))
    return samples


def memory(folders):
    sequence = folders * 6
    path, outputs = job_file(sequence, OUTPUT / "lifecycle/memory")
    samples = monitor(launch(path), outputs)
    errors = [e for s, o in zip(sequence, outputs, strict=True) for e in compare(s, o)]
    return dict(
        samples=samples,
        comparisons=len(sequence),
        errors=errors,
        peak_rss=max(s["rss"] for s in samples),
        peak_private=max(s["private"] for s in samples),
    )


def kill_after_first(path, outputs):
    process, deadline = launch(path), time.monotonic() + 20
    while not (outputs[0] / "resident.json").exists() and process.poll() is None:
        if time.monotonic() > deadline:
            break
        time.sleep(0.005)
    process.kill()
    process.wait(timeout=10)
    return process.returncode


def terminate(folders):
    path, outputs = job_file(folders * 6, OUTPUT / "lifecycle/terminated")
    killed = kill_after_first(path, outputs)
    directory = OUTPUT / "lifecycle/restart"
    directory.mkdir(parents=True, exist_ok=True)
    restarted = resident(folders[:2], directory, "incremental")
    errors = [
        e for s, o in zip(folders, restarted["outputs"], strict=False) for e in compare(s, Path(o))
    ]
    return dict(killed_exit=killed, restart=restarted, errors=errors)


def independent(folders, index):
    directory = OUTPUT / "lifecycle" / f"parallel-{index}"
    directory.mkdir(parents=True, exist_ok=True)
    run = resident(folders[:4], directory, "incremental")
    errors = [e for s, o in zip(folders, run["outputs"], strict=False) for e in compare(s, Path(o))]
    return dict(run=run, errors=errors)


def main():
    folders = [
        Path(p) for p in json.loads((OUTPUT / "benchmark-inputs.json").read_text())["folders"]
    ]
    report = dict(memory=memory(folders), terminated=terminate(folders))
    with ThreadPoolExecutor(max_workers=2) as pool:
        report["parallel"] = list(pool.map(lambda i: independent(folders, i), range(2)))
    write_json(OUTPUT / "lifecycle/results.json", report)
    errors = report["memory"]["errors"] + report["terminated"]["errors"]
    errors += [e for run in report["parallel"] for e in run["errors"]]
    print(json.dumps(dict(peak_rss=report["memory"]["peak_rss"], errors=errors[:3])))
    if errors:
        raise AssertionError("Lifecycle differential failure")


if __name__ == "__main__":
    main()
