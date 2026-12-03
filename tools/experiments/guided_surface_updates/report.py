"""Aggregate measured categories without treating audit latency as full app latency."""

import json
from collections import defaultdict

import numpy as np
from environment import INVENTORY, OUTPUT, ROOT, digest, write_json


def stats(values):
    return dict(
        n=len(values),
        median_ms=float(np.median(values) * 1000),
        p95_ms=float(np.percentile(values, 95) * 1000),
        max_ms=float(max(values) * 1000),
    )


STAGES = ("query", "shell_checks", "bone_checks", "tissue_checks", "invalidation", "input")


def collect_run(run, mask, totals):
    all_values, eligible, wall, _ = totals
    values = (
        run["wall"]
        if run["mode"] == "process"
        else run.get("times", [r["total"] for r in run.get("rows", [])])
    )
    all_values[run["mode"]].extend(values)
    eligible[run["mode"]].extend(v for v, selected in zip(values, mask, strict=True) if selected)
    wall[run["mode"]].append(sum(values) if run["mode"] == "process" else run["wall"])


def benchmarks():
    totals = tuple(defaultdict(list) for _ in range(4))
    for path in sorted((OUTPUT / "benchmarks/query").glob("round-*/results.json")):
        runs = json.loads(path.read_text())
        incremental = next(r for r in runs if r["mode"] == "incremental")["rows"]
        mask = [r["compatible"] for r in incremental]
        for run in runs:
            collect_run(run, mask, totals)
        for row in incremental:
            if row["compatible"]:
                for key in STAGES:
                    totals[3][key].append(row[key])
    return totals


def application():
    rows = json.loads((OUTPUT / "replay.json").read_text())
    return {
        name: stats([r["accepted_seconds"] for r in rows if (r["index"] in range(12, 16)) == lower])
        for name, lower in (("upper", False), ("lower", True))
    }


def memory():
    result = json.loads((OUTPUT / "lifecycle/results.json").read_text())["memory"]
    samples = result.pop("samples")
    result["late_rss_min"] = min(s["rss"] for s in samples if s["completed"] > 100)
    result["late_rss_max"] = max(s["rss"] for s in samples if s["completed"] > 100)
    return result


def summarize():
    values, eligible, wall, stages = benchmarks()
    manifest = json.loads((OUTPUT / "manifest.json").read_text())
    return dict(
        all={k: stats(v) for k, v in values.items()},
        eligible={k: stats(v) for k, v in eligible.items()},
        wall_seconds=wall,
        incremental_stages={k: stats(v) for k, v in stages.items()},
        app=application(),
        memory=memory(),
        original_unchanged=digest(INVENTORY) == manifest["files"][str(INVENTORY)]["sha256"],
    )


def main():
    report = summarize()
    sources = list((ROOT / "tools/experiments/guided_surface_updates").glob("*"))
    report["source_hashes"] = {p.name: digest(p) for p in sources if p.is_file()}
    report["binary_sha256"] = digest(OUTPUT / "resident-audit.exe")
    write_json(OUTPUT / "summary.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
