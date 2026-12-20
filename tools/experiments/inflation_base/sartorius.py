"""Hold the imported sartorius fixed or dock it to the same-index support variants."""
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import igl
import numpy as np
from anthroforge.application.mesh_fit import checkpoint, intake, placement, review
from capture import call, capture, prepared, private
from chart import coefficients, norm
from quality import crossings, samples
from scipy.optimize import linprog
from six_batch import contact, fixed, inspect
from study import trial, write_table
from thigh_support import displacements, validate
from verify import check_case

from anthroforge.native import topology
from anthroforge.native.mesh import NativeCancellation

PELVIS = "2f579735136a4431a64ac3b1e9c6155e"


def scenario(session, target, points, faces):
    resources = session.resources.snapshot()
    raw = intake.triangles(session.engine, points/1000, faces)
    mesh = topology.finalize(raw, None, 0)
    resources.meshes[target.asset] = replace(resources.meshes[target.asset], mesh=mesh)
    return SimpleNamespace(document=session.document, resources=resources,
                           engine=session.engine, skin_pipeline=session.skin_pipeline)


def feasible(a, f):
    _, _, x, n, _ = coefficients(a, f)
    mat = np.c_[n, np.sum(n*x, axis=1)]
    bounds = [(None, None)]*3 + [(0., 3.)]
    result = linprog(np.zeros(4), -mat, np.full(len(f), -.12), bounds=bounds, method="highs")
    if result.status not in (0, 2):
        raise ValueError(result.message)
    return result.success


def footprint(row, a, f):
    row.update(components=igl.facet_components(f)[0], loops=len(igl.boundary_loop_all(f)))
    row.update(positive_projection=feasible(a, f))
    lower = a[f].mean(1)[:, 2] < 650
    row.update(lower_feasible=feasible(a, f[lower]), upper_feasible=feasible(a, f[~lower]))


def inspect_fit(row, data, folder):
    footprint(row, data["a"], data["f"])
    result = dict(case=row["case"])
    try:
        trial(result, data, folder)
    except ValueError as exc:
        row.update(state="rejected", reason=str(exc))
        return
    fresh = check_case(folder, data, result)
    row.update(state=result["state"], shell_p95=round(max(fresh[:2]), 3),
               base_p95=round(fresh[2], 3))


def describe(row, draft, working, guide):
    original = draft.rig.surface.v
    movement = norm(working.v-original)*1000
    row["move_median"], row["move_p95"] = np.round(np.percentile(movement, [50, 95]), 3)
    row["working_crossings"] = crossings(working.v*1000, working.f)
    points = samples(working.v*1000, working.f, 30000, 2077)
    row["working_inside_pct"] = contact(points, guide)["inside_mm1"]


def evaluate(row, scene, draft, guide, target, folder):
    working = placement.fitted(draft.rig, draft.pose)
    describe(row, draft, working, guide)
    cancel = NativeCancellation(scene.engine)
    result = review.preview(scene.document, scene.resources, draft, cancel)
    row.update(proposed=len(result.result), selected=len(result.selected))
    path = folder/(row["case"]+".npz")
    capture(scene, result, working if target is None else target, path)
    with np.load(path) as data:
        inspect_fit(row, data, folder)


def run_mode(scene, draft, target, mode, key, folder):
    guide = checkpoint.surface(scene.resources, draft.target)
    points = samples(target.v*1000, target.f, 30000, 2077)
    row = dict(case=key+"-"+mode, **contact(points, guide))
    try:
        if mode == "dock":
            initial = placement.initial(guide, draft.rig)
            draft = replace(draft, pose=placement.dock(guide, draft.rig, initial))
        evaluate(row, scene, draft, guide, target if mode == "fixed" else None, folder)
    except ValueError as exc:
        row.update(state="error", reason=str(exc))
    print(row, flush=True)
    return row


def compare(session, source, draft, target, stage, folder):
    key = checkpoint.target(session, stage["id"])
    candidate = replace(draft, target=key)
    original = checkpoint.surface(session.resources, key)
    for name, v in displacements(original.v*1000, source):
        validate(v, original.f)
        scene = scenario(session, key, v, original.f)
        label = name + str(stage["number"])
        for mode in ("fixed", "dock"):
            yield run_mode(scene, candidate, target, mode, label, folder)


def run(project, source, folder):
    folder.mkdir(parents=True, exist_ok=False)
    with private(project, PELVIS) as session:
        original = prepared(session, source/"FMA22354.stl")
        draft, target = fixed(session, original, 22354)
        rows = []
        for stage in inspect(session)[4:]:
            for row in compare(session, source, draft, target, stage, folder):
                rows.append(row)
                write_table(folder/"sartorius.csv", rows)
        call(session, "mesh_fit.edit", mesh=original.id, action="delete")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
