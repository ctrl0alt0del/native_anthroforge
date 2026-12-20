"""Control for footprint selection using the project's saved G4 right sartorius."""
import sys
from pathlib import Path

import igl
import numpy as np
from capture import private, review
from chart import norm
from sartorius import PELVIS, inspect_fit
from study import write_table
from thigh_support import LAYERS
from verify import require


def saved(project):
    with private(project, PELVIS) as session:
        obj = next(o for o in session.document.objects if o.name == "Right Sartorius")
        require(obj.support_layer == PELVIS, "Unexpected saved checkpoint")
        sheet = review.Surface.read(session.resources.meshes[obj.result.asset].mesh)
        return sheet.v*1000, sheet.f


def bind(a, guide):
    v, t = guide["v"], guide["t"]
    d2, ids, points = igl.point_mesh_squared_distance(a, v, t)
    require(d2.max() < 1.e-12, "Saved footprint off G4")
    corners = t[ids]
    weights = igl.barycentric_coordinates(points, *v[corners].transpose(1, 0, 2))
    return corners, weights


def control(root, name, sheet, guide):
    with np.load(root/(name+"4-fixed.npz")) as data:
        entry = dict(data)
    for field in ("t", "p", "g", "checkpoint"):
        require(np.array_equal(guide[field], entry[field]), "Nonmatching control")
    a, f = sheet
    corners, w = bind(a, guide)
    delta = (entry["v"]-guide["v"])[corners]
    moved = a + np.einsum("bij,bi->bj", delta, w)
    entry.update(a=moved, f=f)
    row = dict(case=name+"4-saved", median_shift=round(np.median(norm(moved-a)), 3))
    inspect_fit(row, entry, root)
    print(row, flush=True)
    return row


def main(root, project):
    footprint = saved(project)
    with np.load(root/"bare4-fixed.npz") as guide:
        results = [control(root, key, footprint, guide) for key in LAYERS]
    write_table(root/"saved-footprint.csv", results)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
