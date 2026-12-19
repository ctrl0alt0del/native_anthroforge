"""Replay construction and edited supports. All output coordinates in mm."""

import argparse
import csv
import sys
from pathlib import Path

import igl
import numpy as np
from body import CASES, Index, changes, gap_probe, median_time, read, source
from geometry import Review, dot, material
from recapture import apply_binding, discrepancy, require_clear, resolve, resolve_deformed
from reconcile import normals

FOOTPRINTS = {"38928": "38-0", "22330": "36-0", "13398": "02-0"}

HEADER = ("support", "target", "edit", "route", "rows", "max_fresh_error_mm",
          "resolve_ms", "endpoint", "upper_rows", "before_gap_mm", "after_gap_mm", "past_entry_mm")


def initial_upper(root, target, base, faces):
    patch = FOOTPRINTS[target] + ".npz"
    points, n, area = gap_probe.samples(root / "membranes-56/fitted" / patch)
    d2, idx, q = igl.point_mesh_squared_distance(points, base, faces)
    if d2.max() > 1e-12:
        raise Review("Footprint is not on the given guide")
    corners = faces[idx]
    a, b, c = base[corners].transpose(1, 0, 2)
    weights = igl.barycentric_coordinates(q, a, b, c)
    path = source(root, target)
    hits = gap_probe.cast(path, points, n)
    g = np.array([gap_probe.first_gap(h) for h in hits])
    return area, g, corners, weights, n


def remaining(reference, out, area, gap, corners, weights, n):
    """Hold both target and starting guide rays fixed to isolate the lower contribution."""
    used = np.isfinite(gap)
    if not used.any():
        raise Review("Missing upper observations")
    h = dot(material(out - reference, corners, weights), n)[used]
    before = gap[used]
    weights = area[used] / area[used].sum()
    residual = weights @ np.maximum(0, before - h)
    excess = weights @ np.maximum(0, h - before)
    return used.sum(), weights @ before, residual, excess


def outcome(geometry, current, solve, upper):
    base, f, n, donor = geometry
    try:
        binding = current()
        error = discrepancy(base, donor, solve, binding)
        out = apply_binding(base, f, n, donor, solve)
    except Review as issue:
        return ["", str(issue), "", "", "", ""]
    result = remaining(base, out, *upper) if upper is not None else [""] * 4
    return [error, "screened", *result]


def choose(capture, old, maps, p, n, v):
    if maps is None:
        return resolve_deformed(p, n, v, capture.f)
    return resolve(capture, old, p, n, *maps)


def compare(case, capture, old, change, f, upper):
    key, target, _ = case
    edit, p, v, maps = change
    n = normals(p, f)
    fresh = Index(v, capture.f)
    def oracle():
        return require_clear(fresh.bind(p, n))
    result, elapsed = median_time(lambda: choose(capture, old, maps, p, n, v), 5)
    route, binding = result
    error, state, *metrics = outcome((p, f, n, v), oracle, binding, upper)
    return [key, target, edit, route, len(binding.rows), error, elapsed, state, *metrics]


def trial(root, case):
    key, target, number = case
    p, f, vertices, tri = read(root, number, key)
    index = Index(vertices, tri)
    n = normals(p, f)
    original = require_clear(index.bind(p, n))
    upper = initial_upper(root, target, p, f)
    for change in changes(p, vertices, number):
        held = upper if change[0] in ("rest", "slide", "return") else None
        yield compare(case, index, original, change, f, held)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(HEADER)
    for case in CASES:
        for row in trial(root, case):
            writer.writerow([round(x, 7) if isinstance(x, float) else x for x in row])


if __name__ == "__main__":
    main()
