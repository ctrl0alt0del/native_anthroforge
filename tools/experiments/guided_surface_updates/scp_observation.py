"""Measure the real app boundaries while retaining the unchanged worker's evidence."""

import itertools
import threading
import time
from contextlib import contextmanager
from dataclasses import replace
from functools import wraps
from pathlib import Path

from environment import OUTPUT, write_json

ROOT = OUTPUT / "scp-end-to-end"
LABEL = "startup"
EVENTS = []
COUNTER = itertools.count()
LOCK = threading.Lock()


def record(name, started, error="", **metadata):
    event = dict(
        name=name,
        label=LABEL,
        start=started,
        seconds=time.perf_counter() - started,
        thread=threading.get_native_id(),
        error=error,
        **metadata,
    )
    with LOCK:
        EVENTS.append(event)
        write_json(ROOT / "events.json", EVENTS)
    print(f"{LABEL}: {name} {event['seconds']:.3f}s {error}", flush=True)


def measured(function, name):
    @wraps(function)
    def invoke(*args, **kwargs):
        started, error = time.perf_counter(), ""
        try:
            return function(*args, **kwargs)
        except Exception as caught:
            error = str(caught)
            raise
        finally:
            record(name, started, error)

    return invoke


def observe(module, names):
    for name in names:
        setattr(
            module,
            name,
            measured(getattr(module, name), module.__name__.split(".")[-1] + "." + name),
        )


@contextmanager
def retained_directory(prefix):
    folder = ROOT / LABEL / f"{prefix}{next(COUNTER):03d}"
    folder.mkdir(parents=True, exist_ok=False)
    print(f"Retaining worker evidence: {folder}", flush=True)
    yield str(folder)


def process_request(request, detailed):
    args = request.arguments
    if (
        detailed
        and len(args) > 3
        and Path(args[3]).as_posix().endswith("avbd_runtime/bootstrap.py")
    ):
        script = Path(__file__).with_name("scp_worker_profile.py")
        return replace(request, arguments=(*args[:3], str(script), *args[4:]))
    return request


def observe_process(function, detailed):
    @wraps(function)
    def invoke(engine, request, cancel=0):
        request = process_request(request, detailed)
        started = time.perf_counter()
        try:
            return function(engine, request, cancel)
        finally:
            record("process.run", started, arguments=list(request.arguments), log=str(request.log))

    return invoke


def application_modules():
    from anthroforge.application import (
        guide_audit,
        guiding_surface,
        skin_avbd,
        skin_avbd_capture,
        skin_avbd_checkpoints,
    )

    return guide_audit, guiding_surface, skin_avbd, skin_avbd_capture, skin_avbd_checkpoints


def install(detailed=False):
    from anthroforge.native import process

    guide_audit, guiding_surface, skin_avbd, skin_avbd_capture, skin_avbd_checkpoints = (
        application_modules()
    )
    ROOT.mkdir(parents=True, exist_ok=False)
    observe(skin_avbd, ("build", "execute", "mesh_from_output", "stage_evidence", "read_material"))
    observe(skin_avbd_capture, ("stage",))
    observe(skin_avbd_checkpoints, ("prepare", "collect"))
    observe(guiding_surface, ("capture",))
    observe(guide_audit, ("run", "write_scene", "receipt"))
    skin_avbd.TemporaryDirectory = retained_directory
    guide_audit.TemporaryDirectory = retained_directory
    process.run = observe_process(process.run, detailed)
