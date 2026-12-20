"""Audit the original sartorius gap against supplied meshes, independently of docking."""
import sys
from pathlib import Path

import igl
import numpy as np
from chart import coefficients, projection, validate_footprint, verify_chart
from quality import samples
from scipy.optimize import linprog
from study import write_table
from thigh_support import LAYERS, source, validate
from verify import require


def gap_limits(data):
    count, labels = igl.facet_components(data["f"])
    require(count == 2, "Expected two bare G4 regions")
    z = data["a"][data["f"], 2]
    limits = sorted((z[labels == i].min(), z[labels == i].max()) for i in range(count))
    return limits[0][1], limits[1][0]


def segment_hits(mesh, points, target):
    tree = igl.AABB()
    tree.init(*mesh)
    rays = tree.intersect_ray(*mesh, points, target-points)
    return sum(any(0 < event[1] < 1 for event in row) for row in rays)


def missing_band(root, source_dir):
    with np.load(root/"bare4-fixed.npz") as data:
        lo, hi = gap_limits(data)
        p = samples(data["p"], data["g"], 30000, 2077)
        band = p[(p[:, 2] > lo) & (p[:, 2] < hi)]
        _, _, foot = igl.point_mesh_squared_distance(band, data["v"], data["t"])
    rows = []
    for code in LAYERS["all"]:
        hits = segment_hits(source(source_dir, code), band, foot)
        rows.append(dict(source=code, low_mm=lo, high_mm=hi, samples=len(band), segments_hit=hits))
    write_table(root/"segments.csv", rows)
    return band


def witness(a, f):
    # A positive combination cancelling the normals excludes all nonnegative spreads
    # when its weighted dot product with the normalized face centres is negative.
    _, _, x, n, _ = coefficients(a, f)
    mat = np.vstack([n.T, np.ones(len(f))])
    result = linprog((x*n).sum(1), A_eq=mat, b_eq=[0, 0, 0, 1], method="highs")
    if result.status == 2:
        return None
    require(result.success, result.message)
    require(np.max(abs(mat@result.x - [0, 0, 0, 1])) < 1.e-7, "Bad witness")
    return round(result.fun, 6)


def measure(band, data):
    v, t = data["v"], data["t"]
    validate(v, t)
    distances = igl.signed_distance(band, v, t, igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
    median, tail = np.percentile(abs(distances), [50, 95])
    return dict(band_median=round(median, 3), band_p95=round(tail, 3))


def chart_check(a, f):
    ids, remap = np.unique(f, return_inverse=True)
    triangles = remap.reshape(-1, 3)
    points = a[ids]
    try:
        rim = validate_footprint(points, triangles)
        chart = projection(points, triangles)
        verify_chart(chart.project(points), triangles, rim)
    except ValueError as exc:
        return str(exc)
    return "pass"


def halves(data):
    a, f = data["a"], data["f"]
    lower = a[f].mean(1)[:, 2] < 650
    return dict(dock_lower=chart_check(a, f[lower]), dock_upper=chart_check(a, f[~lower]))


def compare(root, stage, layer, band):
    name = layer+stage
    with np.load(root/(name+"-fixed.npz")) as a, np.load(root/(name+"-dock.npz")) as b:
        for k in ("v", "t", "checkpoint"):
            require(np.array_equal(a[k], b[k]), "Guide changed during docking")
        with np.load(root/("bare"+stage+"-fixed.npz")) as bare:
            for k in ("p", "g", "t", "checkpoint"):
                require(np.array_equal(a[k], bare[k]), "Source or topology changed")
        return dict(case=name, **measure(band, a), **halves(b),
                    fixed_witness=witness(a["a"], a["f"]), dock_witness=witness(b["a"], b["f"]))


def main(root, source_dir):
    band = missing_band(root, source_dir)
    rows = [compare(root, stage, name, band) for stage in ("4", "5") for name in LAYERS]
    write_table(root/"band.csv", rows)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
