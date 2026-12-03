"""Collapse overlapping task spans before reporting elapsed coverage."""

import json
import zipfile
from collections import defaultdict


def union_seconds(intervals):
    total, end = 0.0, float("-inf")
    for start, stop in sorted(intervals):
        total += max(0.0, stop - max(start, end))
        end = max(end, stop)
    return total


def task_spans(events):
    kinds = defaultdict(list)
    for event in events:
        if event.get("cat") == "task" and event.get("name") == "execute":
            start, duration = event["ts"] / 1e6, event["dur"] / 1e6
            kinds[event["args"]["kind"]].append((start, start + duration))
    return kinds


def interval_summary(intervals, origin):
    return dict(
        calls=len(intervals),
        aggregate_task_seconds=sum(stop - start for start, stop in intervals),
        union_wall_seconds=union_seconds(intervals),
        first_start_seconds=min(start for start, _ in intervals) - origin,
        last_finish_seconds=max(stop for _, stop in intervals) - origin,
    )


def timeline(path):
    if not path.exists():
        return None
    with zipfile.ZipFile(path) as archive:
        events = json.loads(archive.read("trace.json"))["traceEvents"]
        manifest = json.loads(archive.read("manifest.json"))
    spans = task_spans(events)
    origin = min(start for values in spans.values() for start, _ in values)
    return dict(
        origin="first task execute start; not command start",
        losses=manifest["losses"],
        tasks={kind: interval_summary(values, origin) for kind, values in spans.items()},
    )
