"""Build one regional collision core, then compare two explicit branch fill policies."""

from pathlib import Path
from time import perf_counter

import numpy as np
from avbd_runtime import enclosures, worker


def core_cells(sources, edges, whole):
    if whole or len(sources) == 1:
        return [np.vstack([v for v, _ in sources])]
    return [np.vstack((sources[a][0], sources[b][0])) for a, b in edges]


def build_seed(local, stage, sources, cells):
    regional = worker.module("regional_solid")
    core, (vertices, faces) = regional.construct(stage, cells, 0.085, 400, "bounded-quadric")
    local.write_input(stage / "input.bin", sources)
    seed = stage / "refined"
    local.geometry.ancestry(seed, np.full(len(vertices), -1), np.full(len(faces), -1))
    groups = [stage / "input.bin", stage / "core.bin"]
    local.require_valid(
        local.audit_into(stage / "pre-audit", seed, groups, [stage / "pre-SCP", stage / "pre-core"])
    )
    return seed, core


def solve(local, folder, stage, seed, core, settings):
    fixture = local.stage_fixture(stage, None, folder / "frame.bin", [core])
    local.material_settings(seed, settings)
    with local.shared_worker(stage, 0, "follow") as process:
        local.run_solver(stage, seed, fixture, None, process)
    return local.validate_stage(stage, fixture, True)


def publish(stage, dest, frames, started):
    from shutil import copytree

    copytree(stage / "validated", dest)
    v, f = worker.module("bubble_report").arrays(dest)
    mesh = v[f] - v.mean(axis=0)
    volume = abs(np.einsum("ij,ij->", mesh[:, 0], np.cross(mesh[:, 1], mesh[:, 2]))) / 6
    return dict(
        vertices=len(v),
        triangles=len(f),
        volume=float(volume),
        frames=frames,
        seconds=perf_counter() - started,
    )


def compare(folder, out, settings):
    enclosures.options("follow", settings)
    sources = worker.module("capture_clavicle_l3").read_input(folder / "bones.bin")
    local = worker.module("local_skin_stage")
    results = {}
    for policy in ("parent-child", "whole-subtree"):
        stage = Path(folder, policy)
        stage.mkdir()
        cells = core_cells(sources, settings["edges"], policy == "whole-subtree")
        started = perf_counter()
        seed, core = build_seed(local, stage, sources, cells)
        frames = solve(local, folder, stage, seed, core, settings)
        results[policy] = publish(stage, out / policy, frames, started)
    worker.write(out / "fill.json", dict(settings=settings, results=results))
