"""Prepare every physical source hull for one union and one enclosing subtree remesh."""

import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from subtree_wrap import wrap


def cell_mesh(ctx, index, work):
    physical = ctx.worker.module("spherical_sequences_trial")
    arrays = ctx.worker.module("bubble_report").arrays
    if index == 0:
        ctx.root.prepare(work, ctx.runner.meshes[0], {}, physical)
        physical.call([physical.NATIVE, "hull-seed", work / "raw", work], work, "padding")
        return arrays(work / "hull")
    local = ctx.worker.module("local_skin_stage")
    child = work / "radius"
    child.mkdir()
    local.write_input(child / "input.bin", [ctx.runner.meshes[index]])
    shutil.copyfile(ctx.runner.frame, child / "frame.bin")
    local.geometry.full.child_proposal(work, ctx.runner.meshes[index])
    return arrays(child / "padded-child")


def native_cells(ctx, regional):
    def prepare(index):
        with TemporaryDirectory(dir=ctx.stage) as temp:
            return cell_mesh(ctx, index, Path(temp))

    with ThreadPoolExecutor(max_workers=4) as pool:
        return [
            regional.seed.solid(v, f) for v, f in pool.map(prepare, range(len(ctx.runner.meshes)))
        ]


def assemble(ctx, sites, ratio):
    regional = ctx.worker.module("regional_solid")
    cells = native_cells(ctx, regional)
    ctx.row.update(qhulls=len(cells), assembled_inputs=len(cells))
    union = regional.union(cells)
    parts = len(union.decompose())
    ctx.row.update(parts_before_remesh=parts, cell_union_volume=float(union.volume()))
    if parts != 1:
        raise ValueError(f"Bounded SCP hull union has {parts} disconnected components")
    ctx.row["remesh_stages"] += 1
    result = wrap(regional, ctx.stage, union, sites, ctx.row, ratio)
    regional.seed.save(ctx.stage / "seed", result)
    return ctx.stage / "seed"
