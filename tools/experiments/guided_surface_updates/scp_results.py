"""Summarize current work only; restored stage rows contain historical timings."""

import csv
import json
from collections import Counter
from pathlib import Path

from environment import OUTPUT, write_json
from scp_timeline import timeline


def read(path):
    return json.loads(path.read_text())


def resumed(folder):
    value = read(folder / "resume.json").get("ENCLOSURE")
    return len(value["state"]["rows"]) if value else 0


def native_totals(folders):
    totals = Counter()
    for folder in folders:
        path = folder / "capacity-attempts.json"
        for row in read(path) if path.exists() else []:
            totals["solver_calls"] += 1
            totals["solver_process_seconds"] += row["process_wall_s"]
        path = folder / "solve/relaxation/cuda.csv"
        for row in list(csv.DictReader(path.open())) if path.exists() else []:
            totals["gpu_frames"] += 1
            totals["gpu_frame_seconds"] += float(row["frame_gpu_s"])
        path = folder / "validated/audit.json"
        if path.exists():
            totals["final_audit_internal_seconds"] += read(path)["seconds"]
    return dict(totals)


def worker(folder):
    rows = read(folder / "output/bones/stages.json")
    start = resumed(folder)
    current = rows[start:]
    unique = sorted({Path(row["folder"]) for row in current})
    result = dict(
        restored_sources=start,
        recomputed_sources=len(current),
        physical_stages=len(unique),
        **native_totals(unique),
    )
    if (folder / "worker-trace.json").exists():
        result["trace"] = trace_totals(read(folder / "worker-trace.json"))
    return result


def trace_totals(rows):
    totals, counts, executables = Counter(), Counter(), Counter()
    for row in rows:
        totals[row["name"]] += row["seconds"]
        counts[row["name"]] += 1
        if row["name"] == "process.launch":
            executables[Path(row["arguments"][0]).name] += 1
    return dict(inclusive_seconds=dict(totals), calls=dict(counts), executables=dict(executables))


def changed_jobs(before, after):
    previous = {row["id"] for row in before["jobs"]}
    jobs = [row for row in after["jobs"] if row["id"] not in previous]
    totals = Counter()
    for job in jobs:
        totals[job["scheduling"]["kind"]] += job["elapsed"]
    return dict(
        counts=dict(Counter(j["scheduling"]["kind"] for j in jobs)),
        failures=[j for j in jobs if j["state"] != "succeeded"],
        aggregate_task_seconds=dict(totals),
    )


def trial(result_file):
    result = read(result_file)
    folder = result_file.parent
    result["job_summary"] = changed_jobs(result.pop("before"), result["after"])
    result["after"].pop("jobs")
    result["workers"] = [worker(p) for p in folder.glob("afskin-*")]
    events = read(folder.parent / "events.json")
    result["events"] = event_summary(events, result["label"])
    result["timeline"] = timeline(folder / "app-profile.zip")
    return result


def event_summary(events, label):
    totals, counts = Counter(), Counter()
    for event in events:
        if event["label"] == label:
            totals[event["name"]] += event["seconds"]
            counts[event["name"]] += 1
    return dict(inclusive_seconds=dict(totals), calls=dict(counts))


def main():
    roots = (OUTPUT / "scp-end-to-end", OUTPUT / "scp-with-tissues", OUTPUT / "scp-control")
    rows = [trial(path) for root in roots for path in sorted(root.glob("*/result.json"))]
    write_json(OUTPUT / "scp-profile-results.json", rows)
    for row in rows:
        print(json.dumps(dict(label=row["label"], seconds=row["seconds"], workers=row["workers"])))


if __name__ == "__main__":
    main()
