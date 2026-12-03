"""Real SCP edits: accepted saved geometry through complete app reevaluation."""
# ruff: noqa: E402 -- select the shipped runtime before importing application modules.

import json
import shutil
import time

from environment import INVENTORY, configure, digest, wait_ready, write_json

configure()
import scp_observation as observation

from anthroforge.application.session import Session


def snapshot(session):
    return dict(
        layers=session.command("guide.inspect")["layers"],
        checkpoints=len(session.document.guiding_surface.checkpoints),
        jobs=[j.describe() for j in session.scheduler.jobs],
    )


def reference(session, name):
    entity = next(e for e in session.document.entities if e.name == name)
    return dict(target=entity.id, path=["transform", "scale"], component=0)


def profile_start(session, enabled):
    if enabled:
        session.command("profile.start", seconds=1800, memory_mib=128)


def profile_stop(session, folder, enabled):
    if enabled:
        session.command("profile.stop", path=str(folder / "app-profile.zip"), wait=True)


def record_result(folder, label, name, value, seconds, before, after):
    result = dict(label=label, bone=name, value=value, seconds=seconds, before=before, after=after)
    write_json(folder / "result.json", result)
    print(json.dumps(dict(label=label, seconds=seconds, layers=after["layers"])), flush=True)
    previous = {job["id"] for job in before["jobs"]}
    failures = [j for j in after["jobs"] if j["id"] not in previous and j["state"] != "succeeded"]
    if failures or not all(row["current"] for row in after["layers"]):
        raise RuntimeError(f"Unaccepted update: {label}; inspect {folder / 'result.json'}")
    return True


def edit(session, label, name, value, profile=True):
    observation.LABEL = label
    folder = observation.ROOT / label
    folder.mkdir()
    before = snapshot(session)
    profile_start(session, profile)
    started = time.perf_counter()
    session.command("property.set", reference=reference(session, name), value=value)
    session.wait(1800)
    elapsed, after = time.perf_counter() - started, snapshot(session)
    profile_stop(session, folder, profile)
    return record_result(folder, label, name, value, elapsed, before, after)


def skeletal_sequence(session):
    original = session.command("property.get", reference=reference(session, "Sternum"))["value"]
    if not edit(session, "01-sternum-first", "Sternum", original * 1.005):
        return
    session.command(
        "save", path=str(observation.ROOT / "sternum-edited.anthroforge"), blocked_policy="wait"
    )
    session.wait(300)
    if not edit(session, "02-sternum-reversal", "Sternum", original):
        return
    toe = session.command("property.get", reference=reference(session, "Little_Toe"))["value"]
    edit(session, "03-toe-warm", "Little_Toe", toe * 1.005)


def main():
    observation.install()
    path = observation.ROOT / "inventory-copy.anthroforge"
    shutil.copyfile(INVENTORY, path)
    write_json(observation.ROOT / "input.json", dict(path=str(INVENTORY), sha256=digest(INVENTORY)))
    session = Session("Full SCP update profile")
    try:
        session.command("open", path=str(path))
        wait_ready(session)
        skeletal_sequence(session)
    finally:
        session.close()


if __name__ == "__main__":
    main()
