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


def edit(session, label, name, value):
    observation.LABEL = label
    folder = observation.ROOT / label
    folder.mkdir()
    before = snapshot(session)
    session.command("profile.start", seconds=1800, memory_mib=128)
    started = time.perf_counter()
    session.command("property.set", reference=reference(session, name), value=value)
    session.wait(1800)
    elapsed, after = time.perf_counter() - started, snapshot(session)
    session.command("profile.stop", path=str(folder / "app-profile.zip"), wait=True)
    result = dict(label=label, bone=name, value=value, seconds=elapsed, before=before, after=after)
    write_json(folder / "result.json", result)
    print(json.dumps(dict(label=label, seconds=elapsed, layers=after["layers"])), flush=True)
    return all(row["current"] for row in after["layers"])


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
