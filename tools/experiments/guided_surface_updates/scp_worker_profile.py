"""Observation-only bootstrap around the identical app worker and numerical functions."""

import atexit
import json
import runpy
import subprocess
import sys
import threading
import time
from functools import wraps
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[3]
EVENTS = []
LOCK = threading.Lock()
DESTINATION = Path(sys.argv[2]) / "worker-trace.json"
sys.path.insert(0, str(REPOSITORY / "src/anthroforge"))


def record(name, started, metadata):
    with LOCK:
        EVENTS.append(
            dict(
                name=name,
                start=started,
                seconds=time.perf_counter() - started,
                thread=threading.get_native_id(),
                **metadata,
            )
        )


def measure(function, name):
    @wraps(function)
    def invoke(*args, **kwargs):
        started = time.perf_counter()
        try:
            return function(*args, **kwargs)
        finally:
            record(name, started, {})

    return invoke


def observe(module, names):
    for name in names:
        setattr(module, name, measure(getattr(module, name), module.__name__ + "." + name))


def launch_counter(function):
    @wraps(function)
    def invoke(self, args, *positional, **kwargs):
        started = time.perf_counter()
        try:
            return function(self, args, *positional, **kwargs)
        finally:
            command = (
                [str(value) for value in args] if isinstance(args, (list, tuple)) else [str(args)]
            )
            record("process.launch", started, dict(arguments=command))

    return invoke


def install(worker):
    from avbd_runtime import enclosures, joint_enclosure, root_seed

    observe(enclosures, ("restore", "add_group", "checkpoint"))
    observe(joint_enclosure, ("prepare_pair",))
    observe(root_seed, ("build",))
    local = worker.module("local_skin_stage")
    observe(local, ("run_solver", "validate_stage", "stage_fixture"))
    observe(local.SkinStages, ("physical_stage",))
    observe(worker.module("local_skin_seed"), ("refined_seed", "regional_seed"))
    observe(worker.module("bone_group_audit"), ("run",))
    subprocess.Popen.__init__ = launch_counter(subprocess.Popen.__init__)


def load_recipe(function, worker):
    @wraps(function)
    def invoke(args):
        result = function(args)
        install(worker)
        return result

    return invoke


def main():
    from avbd_runtime import worker

    worker.load_recipe = load_recipe(worker.load_recipe, worker)
    atexit.register(lambda: DESTINATION.write_text(json.dumps(EVENTS, indent=2)))
    runpy.run_path(
        str(REPOSITORY / "src/anthroforge/avbd_runtime/bootstrap.py"), run_name="__main__"
    )


if __name__ == "__main__":
    main()
