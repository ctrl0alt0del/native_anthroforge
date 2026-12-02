"""Evaluate a complete root Follow component with one cold AVBD admission."""

import json
import sys
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "paired_avbd"))
from project_study import configure  # noqa: E402


def combined(meshes):
    offsets = np.cumsum([0] + [len(v) for v, _ in meshes[:-1]])
    faces = [f + start for (_, f), start in zip(meshes, offsets, strict=True)]
    return np.vstack([v for v, _ in meshes]), np.vstack(faces).astype("<i4")


def seed_metrics(worker, seed):
    v, f = worker.module("bubble_report").arrays(seed)
    a, b, c = (v[f] - v.mean(axis=0)).transpose(1, 0, 2)
    volume = abs(np.einsum("ij,ij->", a, np.cross(b, c))) / 6
    return dict(vertices=len(v), triangles=len(f), volume=float(volume))


def cold_material(local, seed, settings):
    nv = (seed / "latest.bin").stat().st_size // 24
    nf = (seed / "faces.bin").stat().st_size // 12
    local.geometry.ancestry(seed, np.full(nv, -1), np.full(nf, -1))
    local.material_settings(seed, settings)


def solve(ctx, seed):
    local = ctx.worker.module("local_skin_stage")
    cold_material(local, seed, ctx.recipe.bones[0].settings)
    local.write_input(ctx.stage / "input.bin", ctx.runner.meshes)
    fix = local.stage_fixture(ctx.stage, None, ctx.runner.frame, [combined(ctx.runner.meshes)])
    with local.shared_worker(ctx.stage, 0, "follow") as process:
        local.run_solver(ctx.stage, seed, fix, None, process)
    attempts = ctx.worker.read(ctx.stage / "capacity-attempts.json")
    ctx.row["solves"] = len(attempts)
    return local.validate_stage(ctx.stage, fix, False)


def prepare(ctx, mode, sites):
    if mode.startswith("wrap"):
        from subtree_cells import assemble

        return assemble(ctx, sites, float(mode[4:]))
    if mode != "global":
        raise ValueError("Choose global or wrap followed by its positive alpha ratio")
    ctx.row.update(qhulls=1, assembled_inputs=len(ctx.runner.meshes), remesh_stages=1)
    return ctx.root.build(ctx.stage, combined(ctx.runner.meshes), {}, sites)


def run(ctx, mode, sites):
    t0 = perf_counter()
    seed = prepare(ctx, mode, sites)
    row = ctx.row
    row["prepare_s"] = perf_counter() - t0
    row["seed"] = seed_metrics(ctx.worker, seed)
    row["frames"] = solve(ctx, seed)
    row["elapsed_s"] = perf_counter() - t0
    row["result"] = seed_metrics(ctx.worker, ctx.stage / "validated")
    row["validation"] = ctx.worker.read(ctx.stage / "validated/validation.json")
    row["audit"] = ctx.worker.read(ctx.stage / "validated/audit.json")


def require_component(worker, capture):
    bones = worker.read(capture / "recipe.json")["bones"]
    entries = worker.read(capture / "components.json")
    roots = {r["component"] for r in entries if r["kind"] == "SCP"}
    if len(roots) != 1 or len(entries) != len(bones):
        raise ValueError("The capture must provide one complete skeletal component")
    for bone, entry in zip(bones, entries, strict=True):
        if not all(entry[k] == v for k, v in bone["source"].items()):
            raise ValueError("Component membership does not match this recipe")
        if bone["route"] != "follow" or bone["settings"] != bones[0]["settings"]:
            raise ValueError("Trial needs a uniform Follow component")


def setup(rt, capture, stage, mode, sites):
    root, worker, runner, recipe = configure(rt, capture)
    require_component(worker, capture)
    stage.mkdir()
    row = dict(
        mode=mode, sites=sites, inputs=len(runner.meshes), qhulls=0, remesh_stages=0, solves=0
    )
    return SimpleNamespace(
        root=root, worker=worker, runner=runner, recipe=recipe, stage=stage, row=row
    )


def trial(rt, capture, stage, mode, sites):
    ctx = setup(rt, capture, stage, mode, sites)
    try:
        run(ctx, mode, sites)
    except Exception as error:
        ctx.row["error"] = str(error)
        raise
    finally:
        ctx.worker.write(stage / "trial.json", ctx.row)
        print(json.dumps(ctx.row), flush=True)


if __name__ == "__main__":
    trial(*map(Path, sys.argv[1:4]), sys.argv[4], int(sys.argv[5]))
