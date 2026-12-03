"""Isolated instrumentation: preserve every full-audit input and receipt."""

import itertools
import threading
import time

from environment import OUTPUT, RUNTIME, write_json

from anthroforge.application import guide_audit
from anthroforge.native import process

COUNTER = itertools.count()
LOCK = threading.Lock()
LABEL = "fixture"


def install(label):
    global LABEL
    LABEL = label
    guide_audit.run = run


def allocate():
    with LOCK:
        folder = OUTPUT / "captures" / LABEL / f"audit-{next(COUNTER):04d}"
        folder.mkdir(parents=True, exist_ok=False)
    return folder


def execute(engine, folder, cancel):
    root = RUNTIME / "avbd"
    exe = root / "build/avbd-envelope/cuda-native/af_vcp_clearance_geometry.exe"
    request = process.Request((str(exe), "batch-audit", str(folder)), root, folder / "audit.log")
    status = process.run(engine, request, cancel)
    if status:
        raise ValueError(f"Full audit exited {status}: {folder}")


def record(started, written, completed, tissues, bones, clearance):
    return dict(
        write_seconds=written - started,
        process_seconds=completed - written,
        tissue_keys=[row.key for row in tissues],
        clearance=clearance,
        bone_count=len(bones),
        label=LABEL,
    )


def run(engine, shell, bones, tissues, frame, clearance, cancel):
    folder, started = allocate(), time.perf_counter()
    guide_audit.write_scene(folder, shell, bones, tissues, frame, clearance)
    written = time.perf_counter()
    execute(engine, folder, cancel)
    completed = time.perf_counter()
    write_json(
        folder / "capture.json", record(started, written, completed, tissues, bones, clearance)
    )
    return guide_audit.receipt(folder, tissues)
