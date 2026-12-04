"""Differential verification of acceptance fields against the shipped full auditor."""

import json
import math
from pathlib import Path

from environment import OUTPUT, write_json
from scene_io import tissue_paths

IGNORED = {"seconds", "candidate_pairs"}


def equivalent(value, other):
    if isinstance(value, float) and isinstance(other, (int, float)):
        return math.isclose(value, other, rel_tol=1e-10, abs_tol=1e-12)
    return value == other


def compare_file(reference, candidate):
    expected = json.loads(reference.read_text())
    actual = json.loads(candidate.read_text())
    errors = []
    for key, value in expected.items():
        if key in IGNORED:
            continue
        other = actual.get(key)
        if not equivalent(value, other):
            errors.append(dict(path=str(reference), field=key, reference=value, actual=other))
    return errors


def compare(reference, candidate):
    paths = [
        "bones/audit.json",
        "bones/validation.json",
        "obstacles/audit.json",
        "obstacles/validation.json",
        "audit.json",
    ]
    paths += [f"check-{i}/audit.json" for i in range(1, len(tissue_paths(reference)))]
    return [error for path in paths for error in compare_file(reference / path, candidate / path)]


def main():
    folders = json.loads((OUTPUT / "benchmark-inputs.json").read_text())["folders"]
    errors, tested = [], 0
    for result in sorted((OUTPUT / "benchmarks/query").glob("round-*/results.json")):
        for row in json.loads(result.read_text()):
            for source, output in zip(folders, row.get("outputs", []), strict=False):
                errors += compare(Path(source), Path(output))
                tested += 1
    write_json(OUTPUT / "differential.json", dict(comparisons=tested, errors=errors))
    print(json.dumps(dict(comparisons=tested, errors=errors[:5])))
    if errors:
        raise AssertionError(f"{len(errors)} differential mismatches")


if __name__ == "__main__":
    main()
