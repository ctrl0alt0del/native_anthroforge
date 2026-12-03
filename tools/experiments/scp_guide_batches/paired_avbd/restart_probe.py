"""Compare a resident warm step with reopening its saved inputs in a fresh CUDA process."""

import json
import sys
from pathlib import Path

from root_study import WARM, resident, sequence


def replay(exe, auditor, inputs, mode, dest):
    dest.mkdir()
    plan = dest / "schedule.txt"
    proc = resident(exe, plan)
    try:
        row = sequence(proc, exe, auditor, inputs, dest, plan, [mode])
    finally:
        proc.stdin.close()
        proc.wait(timeout=30)
    return next(iter(row.values()))


CHECKPOINT_CASES = [
    ("common", 2, 0),
    ("common", 1, 1),
    ("common", 3, 2),
    ("own-one", 1, 0),
    ("own-hybrid", 3, 0),
]


def compare(folder, exe, auditor, out):
    records = {}
    for name, mode, i in CHECKPOINT_CASES:
        dest = out / f"{name}-{mode}"
        inputs = folder / name
        row = replay(exe, auditor, inputs, mode, dest)
        old = inputs / f"m{mode}-{i}" / "relaxation"
        new = dest / f"m{mode}-0" / "relaxation"
        same = {file: (new / file).read_bytes() == (old / file).read_bytes() for file in WARM}
        records[dest.name] = dict(same=same, audit=row["audit"], transfer=row["transfer"])
    return records


def main(folder, exe, auditor, out):
    out.mkdir()
    summary = {}
    for case in ("solve-symmetric", "solve-real"):
        target = out / case
        target.mkdir()
        summary[case] = compare(folder / case, exe, auditor, target)
    (out / "results.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
