"""Record consecutive real app VCP edits, including reversals and alternating sites."""
# ruff: noqa: E402 -- configure the isolated runtime before importing application modules.

import json
import shutil
import time

from environment import OUTPUT, configure, wait_ready, write_json

configure()
import audit_capture
from fixture import profile

from anthroforge.application.session import Session


def edit(session, row, factor, index):
    spec = dict(row["spec"], depth=row["spec"]["depth"] * factor)
    audit_capture.LABEL = f"replay-{index:03d}"
    start = time.perf_counter()
    session.command("tissue.inflation", target=row["id"], changes=dict(profile=profile(spec)))
    states = wait_ready(session)
    return dict(
        index=index,
        name=spec["name"],
        factor=factor,
        accepted_seconds=time.perf_counter() - start,
        layers=states,
    )


def sequence(rows):
    changes = [(14, 1.1), (14, 1.2), (14, 1), (14, 1.05), (14, 1.15), (14, 1)] * 2
    changes += [(0, 1.1), (9, 1.2), (0, 1), (9, 1), (14, 1.15), (14, 1)]
    return [(rows[i], factor) for i, factor in changes]


def run(session):
    rows = json.loads((OUTPUT / "fixture.json").read_text())
    records = []
    for index, (row, factor) in enumerate(sequence(rows)):
        record = edit(session, row, factor, index)
        records.append(record)
        write_json(OUTPUT / "replay.json", records)
        print(json.dumps({k: v for k, v in record.items() if k != "layers"}), flush=True)


def main():
    audit_capture.install("replay")
    path = OUTPUT / "replay.anthroforge"
    shutil.copyfile(OUTPUT / "synthetic-muscles.anthroforge", path)
    session = Session("Consecutive validation experiment")
    try:
        session.command("open", path=str(path))
        wait_ready(session)
        run(session)
    finally:
        session.close()


if __name__ == "__main__":
    main()
