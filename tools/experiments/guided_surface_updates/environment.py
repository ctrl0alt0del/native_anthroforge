"""Owned experiment paths and the pinned shipped numerical runtime."""

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = Path(
    os.environ.get(
        "AF_GUIDE_STUDY_OUTPUT", "E:/development/anthroforge/build/guided-surface-update-study"
    )
)
INVENTORY = Path("E:/development/anthroforge/dist/0.4.5/58-bone skeleton - SCP only.anthroforge")
RUNTIME = Path(os.environ.get(
    "AF_GUIDE_RUNTIME",
    "E:/development/anthroforge/dist/0.4.5/AnthroForge.dist/anthroforge/_runtime",
))


def configure():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.path.insert(0, str(ROOT / "src"))
    os.environ["ANTHROFORGE_NATIVE_LIBRARY"] = str(RUNTIME / "bin/af_native.dll")
    from anthroforge.application import skin_avbd_runtime

    skin_avbd_runtime.PACKAGE = RUNTIME
    OUTPUT.mkdir(parents=True, exist_ok=True)


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")


def wait_ready(session, timeout=300):
    session.wait(timeout)
    states = session.command("guide.inspect")["layers"]
    failed = [(job.kind, job.error) for job in session.scheduler.jobs if job.error]
    if not all(row["current"] for row in states):
        raise RuntimeError(str(dict(layers=states, failures=failed[-5:])))
    return states
