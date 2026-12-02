"""Time Follow work and retain native memory counters before each wave is cleaned."""

import csv
import json
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from functools import wraps
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent / "paired_avbd"))
from project_study import configure  # noqa: E402


def rows(path):
    with path.open() as file:
        return list(csv.DictReader(file))


def record_stage(folder, seconds):
    cuda = rows(folder / "cuda.csv")
    contacts = rows(folder / "contact-batches.csv")
    return dict(
        seconds=seconds,
        gpu=sum(float(r["frame_gpu_s"]) for r in cuda),
        frames=len(cuda),
        gpu_bytes=max(int(r["owned_peak"]) for r in cuda),
        contacts=sum(int(r["contacts"]) for r in contacts),
        spills=max(int(r["spills"]) for r in contacts),
    )


@contextmanager
def monitor(command, path):
    with path.open("w") as output:
        process = subprocess.Popen(
            command,
            stdout=output,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        try:
            yield
        finally:
            process.terminate()
            process.wait()


@contextmanager
def instruments(out):
    gpu = ["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu"]
    counters = [rf"\GPU Adapter Memory(*)\{kind} Usage" for kind in ("Dedicated", "Shared")]
    with ExitStack() as stack:
        stack.enter_context(monitor([*gpu, "--format=csv,nounits", "-lms", "250"], out / "gpu.csv"))
        stack.enter_context(monitor(["typeperf", *counters, "-si", "1"], out / "wddm.csv"))
        yield


def timer(module, name, out, native=False):
    original = getattr(module, name)

    @wraps(original)
    def run(*args, **kwargs):
        start = perf_counter()
        result = original(*args, **kwargs)
        elapsed = perf_counter() - start
        metrics = (
            record_stage(args[0] / "solve/relaxation", elapsed) if native else {"seconds": elapsed}
        )
        append_measurement(out, name, metrics)
        return result

    setattr(module, name, run)


def append_measurement(out, name, metrics):
    with (out / "profile.jsonl").open("a") as stream:
        stream.write(json.dumps(dict(phase=name, **metrics)) + "\n")


def instrument_phases(follow, local, out):
    for module, name in ((follow, "prepare_all"), (local, "validate_stage"), (local, "run_solver")):
        timer(module, name, out, name == "run_solver")


def configure_retry(follow, bones, fallback):
    if fallback is None:
        return
    if fallback != "--subgroups":
        raise ValueError(f"Unknown retry option {fallback!r}")
    from subgroup_retry import install

    install(follow, bones)


def main(rt, capture, out, mode, fallback=None):
    _, worker, runner, recipe = configure(rt, capture)
    import follow

    out.mkdir()
    instrument_phases(follow, worker.module("local_skin_stage"), out)
    settings = worker.read(capture / "recipe.json")
    configure_retry(follow, settings["bones"], fallback)
    waves = worker.read(capture / (mode + ".json"))
    with instruments(out):
        follow.execute(capture, out, runner, recipe, settings, waves)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:4]), *sys.argv[4:])
