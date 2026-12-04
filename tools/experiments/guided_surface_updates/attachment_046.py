"""Measure complete accepted transport updates; failure is recorded separately from speed."""
# ruff: noqa: E402 -- select runtime paths before importing application modules.

import faulthandler
import json
import shutil
import sys
import time
from pathlib import Path

from environment import INVENTORY, OUTPUT, configure, digest, write_json

configure()
from anthroforge.application.session import Session


def state(session):
    return dict(
        layers=session.command("guide.inspect")["layers"],
        jobs=[job.describe() for job in session.scheduler.jobs],
    )


def timed(session, command, **arguments):
    prior = {job.id for job in session.scheduler.jobs}
    started = time.perf_counter()
    session.command(command, **arguments)
    completed = wait(session, command)
    result = state(session)
    result["seconds"] = time.perf_counter() - started
    result["new_jobs"] = [job for job in result.pop("jobs") if job["id"] not in prior]
    result["accepted"] = completed and all(row["current"] for row in result["layers"])
    result["accepted"] &= all(job["state"] == "succeeded" for job in result["new_jobs"])
    print(
        json.dumps(dict(command=command, seconds=result["seconds"], accepted=result["accepted"])),
        flush=True,
    )
    return result


def wait(session, command):
    try:
        session.wait(1800 if command == "guide.layer.build" else 60)
        return True
    except TimeoutError:
        return False


def settle(session, folder, phase):
    try:
        session.wait(60)
    finally:
        write_json(folder / (phase + ".json"), state(session))


def sequence(session, folder):
    name, ref = edit_reference(session)
    original = session.command("property.get", reference=ref)["value"]
    factor = float(
        next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--factor=")), "1.005")
    )
    changed = original + 0.01 if "--rigid" in sys.argv else original * factor
    results = []
    for label, value in ((name, changed), ("reversal", original)):
        result = timed(session, "property.set", reference=ref, value=value)
        write_json(folder / (label + ".json"), result)
        results.append(result)
        if not result["accepted"]:
            break
    return results


def edit_reference(session):
    name = next(
        (value.split("=", 1)[1] for value in sys.argv if value.startswith("--bone=")), "Sternum"
    )
    entity = next(e for e in session.document.entities if e.name == name)
    if "--rigid" in sys.argv:
        entity = next(e for e in session.document.entities if not e.parent)
    field = "position" if "--rigid" in sys.argv else "scale"
    return entity.name, dict(target=entity.id, path=["transform", field], component=0)


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else INVENTORY
    folder = OUTPUT / ("attachment-046-" + str(time.time_ns()))
    folder.mkdir(parents=True)
    path = folder / "input.anthroforge"
    shutil.copyfile(source, path)
    write_json(folder / "input.json", dict(path=str(source), sha256=digest(source)))
    with_session(path, folder)


def with_session(path, folder):
    faulthandler.dump_traceback_later(60, repeat=True)
    print(str(folder), flush=True)
    session = Session("0.4.6 complete attachment update qualification")
    try:
        initialize(session, path, folder)
    finally:
        session.close()


def initialize(session, path, folder):
    session.command("open", path=str(path))
    settle(session, folder, "opened")
    faulthandler.cancel_dump_traceback_later()
    result = dict(accepted=True)
    if "--bound" not in sys.argv:
        result = timed(session, "guide.layer.build", layer="root")
    write_json(folder / "build.json", result)
    if result["accepted"]:
        session.command("save", path=str(folder / "bound.anthroforge"), blocked_policy="wait")
        sequence(session, folder)


if __name__ == "__main__":
    main()
