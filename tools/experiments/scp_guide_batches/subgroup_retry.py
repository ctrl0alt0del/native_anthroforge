"""Isolate the cost of falling back to single SCPs after a wide Follow batch conflicts."""

import json
from itertools import groupby


def authored_groups(indices, bones):
    by_owner = groupby(indices, key=lambda i: bones[i]["source"]["owner"])
    return [list(members) for _, members in by_owner]


def execute_groups(ordinary_wave, job, groups, runner, steps, process):
    events = []
    for index, group in enumerate(groups):
        stage = job / f"retry-{index}"
        stage.mkdir()
        mode, frames, reason = ordinary_wave(stage, group, runner, steps, process)
        events.append(dict(indices=group, mode=mode, frames=frames, reason=reason))
    return events


def try_subgroups(follow, ordinary_wave, job, indices, groups, runner, steps, process):
    if len(groups) == 1:
        return ordinary_wave(job, indices, runner, steps, process)
    try:
        return "joint", follow.apply_batch(job, indices, runner, process, steps), ""
    except follow.patches.IncompatiblePatches as error:
        cause = str(error)
    events = execute_groups(ordinary_wave, job, groups, runner, steps, process)
    details = json.dumps(dict(cause=cause, groups=events))
    return "subgroup-retry", sum(e["frames"] for e in events), details


def install(follow, bones):
    ordinary_wave = follow.run_wave

    def retry(job, indices, runner, steps, process):
        groups = authored_groups(indices, bones)
        return try_subgroups(follow, ordinary_wave, job, indices, groups, runner, steps, process)

    follow.run_wave = retry
