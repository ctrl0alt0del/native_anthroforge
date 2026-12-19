"""Measure a material height field and its dependent at edited settings on supplied guides."""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from body import CASES, Index, median_time, read, twist
from geometry import Review, dot
from recapture import require_clear
from reconcile import height_field, normals, propose, screen
from recover import initial_upper, remaining
from transforms import mapping

HEADER = ("support", "target", "edit", "rows", "peak_mm", "field_ms", "apply_ms",
          "check_ms", "endpoint", "upper_rows", "before_gap_mm", "after_gap_mm", "past_entry_mm")


def capture_profile(p, f, vertices, tri):
    axis = normals(p, f)
    binding = require_clear(Index(vertices, tri).bind(p, axis))
    field = binding.resolve(p, vertices)
    h = dot(field.motion, axis[field.rows])
    peak = h.max(initial=0.)
    if peak <= 0 or np.any(h < 0):
        raise Review("No usable positive profile")
    return field.rows, peak, h / peak


def edits(p, number, pivot):
    yield "rest", p, 1.
    yield "larger", p, 1.15
    warp, _ = mapping("widen", pivot, number)
    yield "widen", warp.apply(p), 1.
    yield "twist", twist(p, pivot), 1.
    yield "return", p, 1.


def evaluate(p, f, profile, size, upper):
    rows, peak, shape = profile
    n = normals(p, f)
    scaled = peak * size
    field, generate = median_time(lambda: height_field(rows, n, scaled * shape), 31)
    result, apply = median_time(lambda: propose(p, n, [field]), 11)
    try:
        _, check = median_time(lambda: screen(p, f, result), 3)
    except Review as ex:
        return [len(rows), scaled, generate, apply, "", str(ex), "", "", "", ""]
    stats = remaining(p, result, *upper) if upper is not None else [""] * 4
    return [len(rows), scaled, generate, apply, check, "screened", *stats]


def trial(root, key, target, number):
    p, f, vertices, tri = read(root, number, key)
    profile = capture_profile(p, f, vertices, tri)
    upper = initial_upper(root, target, p, f)
    for name, current, size in edits(p, number, vertices.mean(0)):
        held = upper if current is p else None
        yield [key, target, name, *evaluate(current, f, profile, size, held)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(HEADER)
    for case in CASES:
        for row in trial(root, *case):
            writer.writerow([round(x, 7) if isinstance(x, float) else x for x in row])


if __name__ == "__main__":
    main()
