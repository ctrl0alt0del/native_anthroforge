"""One Follow pair from reservation through atomic, audited checkpoint creation."""

import subprocess
from time import perf_counter

import numpy as np
from avbd_runtime import guide_ancestry, worker

from .checkpoint import FLIP, compact, copy_attribution, write_state
from .portable import complete_files
from .seams import Declined, boundary_pairs, fitted_rims, new_faces, quality


def mesh(path):
    return worker.module("bubble_report").arrays(path)


def reserve(job, parent, stage, runner, step, idx):
    out = job / "reservation"
    out.mkdir()
    local = worker.module("local_skin_stage")
    inputs = [*runner.meshes[:idx], runner.meshes[idx + 1]]
    fixture = local.geometry.physical.fixture(out, parent, inputs)
    v, f = mesh(stage / "fixture/radius/padded-child")
    dest = fixture / "radius/padded-child"
    dest.mkdir()
    (v * FLIP).astype("<f8").tofile(dest / "latest.bin")
    f[:, ::-1].astype("<i4").tofile(dest / "faces.bin")
    return cut(local, out, fixture, step.settings, parent)


def cut(local, out, fixture, settings, parent):
    full = local.geometry.full
    if settings:
        path = local.geometry.limb.shoulder_join(
            out, fixture, settings, dict(folder=str(out), wall={})
        )
    else:
        path = out / "proposal"
        receipt = full.join(fixture, path, "join-cell", 0.5)
        full.admit_join(receipt, path)
    old = np.fromfile(path / "joined/source-faces.bin", "<i4")
    return np.setdiff1d(np.arange(len(mesh(parent / "validated")[1])), old[old >= 0])


def source_seed(job, runner, steps, idx):
    stage = job / "source"
    stage.mkdir()
    seed = runner.physical_stage(idx, steps[idx], stage)
    worker.module("local_skin_stage").material_settings(seed, steps[idx].settings)
    return stage, seed


def solve(stage, seed, runner, idx, proc, record):
    local = worker.module("local_skin_stage")
    fixture = local.stage_fixture(stage, runner.parent, runner.frame, runner.obstacles)
    local.run_solver(stage, seed, fixture, runner.parent, proc)
    frames = local.validate_stage(stage, fixture, False)
    guide_ancestry.record(stage, runner.parent, idx)
    record["source_warm"] = worker.read(stage / "solve/warm-transfer.json")
    record["source_geometry_hash"] = hash_file(stage / "validated/latest.bin")
    return frames


def hash_file(path):
    import hashlib

    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def destination(seed, reserved, record):
    origins = np.fromfile(seed / "old-faces.bin", "<i4")
    donor = np.flatnonzero(origins < 0)
    removed = np.flatnonzero(np.isin(origins, reserved))
    record.update(
        reserved=len(reserved), survived=len(removed), overlap=len(reserved) - len(removed)
    )
    return donor, removed


def weld(v, donor, cut_faces, record):
    a, b, anchors, inserts = fitted_rims(v, v * FLIP, donor, cut_faces, record)
    record.update(
        donor_rim=len(a),
        target_rim=len(b),
        rim_adjustment=float(np.linalg.norm(v[a] * FLIP - v[anchors], axis=1).max()),
    )
    mapping = np.arange(len(v)) + len(v)
    mapping[a] = anchors
    return new_faces(v, donor, mapping, inserts)


def build_graft(state, original, removed, record):
    v, f = state
    donor = f[original, ::-1]
    tri, idx, pieces = weld(v, donor, f[removed], record)
    graft = compact(v, f, removed, tri, original[idx], pieces)
    record.update(
        donor_quality=quality(v, donor),
        copy_quality=quality(graft.vertices, graft.faces[-len(tri) :]),
    )
    return graft


def validate(stage, shell, graft, runner, idx, rec):
    from .manifold import check

    check(graft.faces, graft.vertices)
    return audit_shell(stage, shell, runner, idx, rec)


MESH_ERRORS = ("non-manifold", "nonmanifold", "invalid mesh", "invalid face", "degenerate triangle")


def run_auditor(audit, stage, shell):
    try:
        return audit.run(stage / "audit", shell, [stage / "input.bin"])
    except subprocess.CalledProcessError as error:
        message = (stage / "audit/native.log").read_text(errors="replace").strip()
        if any(fragment in message.lower() for fragment in MESH_ERRORS):
            raise Declined(f"native mesh rejection: {message}") from error
        raise RuntimeError(f"Native audit exited {error.returncode}: {message}") from error


def audit_shell(stage, shell, runner, idx, rec):
    local = worker.module("local_skin_stage")
    local.write_input(stage / "input.bin", runner.meshes[: idx + 2])
    audit = worker.module("bone_group_audit")
    results = run_auditor(audit, stage, shell)
    rec["audit"] = results["bones"]
    try:
        audit.require_valid(results)
    except ValueError as error:
        raise Declined(f"geometry: {results['bones']['geometry']}") from error
    if rec["copy_quality"]["under_one"]:
        raise Declined("copied triangles below one degree")
    audit.publish_group(stage / "audit/bones", stage / "validated")


def write_geometry(path, graft):
    path.mkdir(parents=True)
    graft.vertices.astype("<f8").tofile(path / "latest.bin")
    graft.faces.tofile(path / "faces.bin")


def publish(job, source, graft, state, runner, idx, rec):
    dest = job / "copy"
    path = dest / "solve/relaxation"
    write_geometry(path, graft)
    bones = sum(len(x[0]) for x in runner.meshes[: idx + 1])
    validate(dest, path, graft, runner, idx, rec)
    rec["checkpoint"] = write_state(source, path, graft, *state, bones)
    copy_attribution(source, dest, graft, idx)
    complete_files(dest, runner.frame, rec["source_frames"])
    rec["copy_vertices"] = len(graft.vertices)
    rec["copy_faces"] = len(graft.faces)
    runner.parent = dest
    runner.obstacles = runner.meshes[: idx + 2].copy()


def attempt(job, runner, steps, idx, proc, record):
    times = record["phases"] = {}
    start = perf_counter()
    stage, seed = source_seed(job, runner, steps, idx)
    times["prepare"] = perf_counter() - start
    reserved = reserve(job, runner.parent, stage, runner, steps[idx + 1], idx)
    times["reserve"] = perf_counter() - start - times["prepare"]
    original, removed = destination(seed, reserved, record)
    return complete_pair(job, runner, idx, proc, record, stage, seed, original, removed)


def complete_pair(job, runner, idx, proc, record, stage, seed, original, removed):
    if record.get("strategy") == "multi":
        v, f = mesh(seed)
        boundary_pairs(v, f[original, ::-1], f[removed], record)
    start = perf_counter()
    record["source_frames"] = solve(stage, seed, runner, idx, proc, record)
    record["phases"]["solve"] = perf_counter() - start
    state = mesh(stage / "validated")
    graft = build_graft(state, original, removed, record)
    record["phases"]["fit"] = perf_counter() - start - record["phases"]["solve"]
    start = perf_counter()
    publish(job, stage, graft, state, runner, idx, record)
    record["phases"]["publish"] = perf_counter() - start
    return record["source_frames"]
