"""Attach the mirror-block CUDA trial to the frozen 0.4.5 Follow replay."""

import json
import os
import shutil
import sys
from itertools import groupby
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from orbits import correspondence, eligible, matching_faces, mesh, write_plan  # noqa: E402
from owned_patch import owned_pairs  # noqa: E402


def configure(runtime, folder):
    study = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(study), str(study.parents[2] / "src/anthroforge"), str(runtime)]
    from avbd_runtime import enclosures, root_seed, worker

    recipe, target = worker.load_recipe(SimpleNamespace(runtime=runtime, folder=folder))
    enclosures.options("follow", worker.read(folder / "recipe.json"))
    handle_finished_probe(worker.module("quality_mesh_trial"))
    group = worker.module("skin_bone_run").BoneRun(folder, recipe)
    runner = root_seed.stages(folder, group.meshes, recipe.frame, target)
    return root_seed, worker, runner, recipe


def handle_finished_probe(module):
    original = module.wait_process

    def wait(process, timeout):
        try:
            return original(process, timeout)
        except module.psutil.NoSuchProcess:
            process.wait(timeout=timeout)
            return 0.0

    module.wait_process = wait


def guarded_seed(seed, expected):
    def build(folder, bone, row, count):
        if not np.array_equal(bone[0], expected[0]) or not np.array_equal(bone[1], expected[1]):
            raise ValueError("The saved symmetric seed belongs to a different root.")
        target = folder / "seed"
        shutil.copytree(seed, target)
        return target

    return build


def is_symmetric(geometry):
    v, f = geometry
    ids, remap = np.unique(f, return_inverse=True)
    mapped = correspondence(v[ids], 1e-9)
    return np.all(mapped >= 0) and matching_faces(remap.reshape(f.shape).astype("i8"), mapped).all()


def exclude_box(v, partner, geometry, padding):
    points = geometry[0][np.unique(geometry[1])]
    lo, hi = points.min(axis=0) - padding, points.max(axis=0) + padding
    keep = np.any((v < lo) | (v > hi), axis=1)
    return np.where(keep & keep[partner.clip(0)], partner, -1)


def obstacle_guard(v, partner, unique, scale):
    for geometry in unique.values():
        partner = exclude_box(v, partner, geometry, scale * 0.06)
    return partner


def source_bounds(steps, meshes):
    group = {}
    for row, g in zip(steps, meshes, strict=True):
        group.setdefault(row["source"]["owner"], []).append(g)
    return {key: is_symmetric(items[0]) for key, items in group.items() if len(items) == 1}


def kept_metrics(seed, parent, v, f):
    lengths = np.linalg.norm(v[f[:, [1, 2, 0]]] - v[f[:, [2, 0, 1]]], axis=2)
    face_ids = np.fromfile(seed / "old-faces.bin", "<i4")
    old_vertex = np.fromfile(seed / "old-vertices.bin", "<i4")
    old = parent / "solve/relaxation"
    previous = np.fromfile(old / "edge-metrics.bin", "<f8").reshape(-1, 3)
    faces = np.fromfile(old / "faces.bin", "<i4").reshape(-1, 3)
    retained = face_ids >= 0
    ratio = np.fromfile(seed / "length-ratio.bin", "<f8")[0]
    lengths *= ratio
    corners = np.argmax(
        old_vertex[f[retained]][:, :, None] == faces[face_ids[retained], None, :], axis=2
    )
    lengths[retained] = np.take_along_axis(previous[face_ids[retained]], corners, axis=1)
    return lengths


def verify_material(f, partner, lengths):
    lookup = {tuple(sorted(t)): i for i, t in enumerate(f.tolist())}
    valid = np.all(partner[f] >= 0, axis=1)
    for i in np.flatnonzero(valid):
        mirror = partner[f[i]]
        j = lookup.get(tuple(sorted(mirror)), -1)
        if j < 0:
            continue
        corners = np.argmax(mirror[:, None] == f[j], axis=1)
        if np.max(np.abs(lengths[i] - lengths[j, corners])) > 1e-9:
            partner[f[i]] = partner[f[j]] = -1
    return partner


def pair_count(partner):
    return int(np.count_nonzero((partner >= 0) & (partner != np.arange(len(partner)))) // 2)


def input_count(fixture):
    with (fixture / "input.bin").open("rb") as stream:
        return int(np.fromfile(stream, "<i4", 1)[0])


class Study:
    def __init__(self, out, folder, mode, reader, settings):
        self.out, self.mode = out, mode
        self.plan = out / "schedule.txt"
        self.steps = settings["bones"]
        self.meshes = reader.read_input(folder / "bones.bin")
        self.undoubled = source_bounds(self.steps, self.meshes)
        self.scale = np.fromfile(folder / "frame.bin", "<f8")[3]
        self.rows = []

    def qualify(self, v, f, seed, parent, count, partner):
        supported = partner
        if count > 1 and np.any(partner >= 0):
            active = self.unmatched_obstacles(count)
            supported = obstacle_guard(v, partner, active, self.scale)
            if self.mode == 4:
                active.pop(self.steps[0]["source"]["owner"], None)
                owned = owned_pairs(v, f, seed, parent, partner, active.values(), self.scale * 0.06)
                supported = np.where(owned >= 0, owned, supported)
            partner = verify_material(f, supported.copy(), kept_metrics(seed, parent, v, f))
        return partner, pair_count(supported)

    def unmatched_obstacles(self, count):
        groups = {}
        for row, geometry in zip(self.steps[:count], self.meshes[:count], strict=True):
            groups.setdefault(row["source"]["owner"], []).append(geometry)
        return {
            key: group[0]
            for key, group in groups.items()
            if len(group) == 1 and not self.undoubled.get(key, False)
        }

    def plan_stage(self, seed, parent, fixture):
        v, f = mesh(seed)
        partner = eligible(v, f, 1e-9)
        geometric = pair_count(partner)
        count = input_count(fixture)
        partner, supported = self.qualify(v, f, seed, parent, count, partner)
        solver_mode = 2 if self.mode == 4 else self.mode
        pairs = write_plan(self.plan, v, f, partner, solver_mode)
        seam = int(sum(partner == np.arange(len(v)))) if pairs else 0
        info = dict(inputs=count, vertices=len(v), geometric_pairs=geometric)
        return dict(info, supported_pairs=supported, pairs=pairs, seam=seam)

    def wrapped(self, original):
        def solve(folder, seed, fixture, parent, worker):
            started = perf_counter()
            info = self.plan_stage(seed, parent, fixture)
            info["prepare_seconds"] = perf_counter() - started
            original(folder, seed, fixture, parent, worker)
            info["solver_seconds"] = perf_counter() - started - info["prepare_seconds"]
            self.rows.append(info)
            (self.out / "coverage.json").write_text(json.dumps(self.rows))

        return solve


def install_trial(root, worker, folder, out, exe, source, mode, settings):
    local = worker.module("local_skin_stage")
    reader = worker.module("capture_clavicle_l3")
    out.mkdir()
    study = Study(out, folder, mode, reader, settings)
    root.build = guarded_seed(
        source / "seed", reader.read_input(source / "local-input/input.bin")[0]
    )
    local.SOLVER = exe
    local.run_solver = study.wrapped(local.run_solver)
    os.environ["AF_STUDY_MIRROR_PLAN"] = str(study.plan)


def run(runtime, folder, out, exe, source, mode):
    root, worker, runner, recipe = configure(runtime, folder)
    import follow

    settings = json.loads((folder / "recipe.json").read_text())
    install_trial(root, worker, folder, out, exe, source, mode, settings)
    follow.execute(folder, out, runner, recipe, settings, waves(settings["bones"]))


def waves(steps):
    return [
        [i for i, _ in rows]
        for _, rows in groupby(enumerate(steps), lambda pair: pair[1]["source"]["owner"])
    ]


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:6]), int(sys.argv[6]))
