"""Measure intersections of supplied reference solids with sampled guide-to-muscle gaps."""

import argparse
import csv
import sys
from pathlib import Path

import igl
import numpy as np

STL = np.dtype([("normal", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
# These targets use unchanged atlas positions in the original pose study.
CASES = {
    "02": "9756 9757 9758 BP28 7875 7886 7913 7976 8070 8194 8248 13295",
    "03": "13892 22344 11336 13295",
    "04": "13892 22344 13377 13398 9756 9757 9758",
    "35": "22330 22332 22340 22324 22338 22459 22448",
    "36": "22332 22340 22324",
    "38": "38934 38930 38932 22354 22456 22322",
    "41": "38934 38928 38932 22456 22459 22452 43883 22322",
    "43": "22459 22456 22452 43886 22448 22358 22354",
    "48": "35192 65018 22591 22544",
    "49": "35192 65018 22548 22558",
}
TARGETS = {
    "02": "13398", "03": "13377", "04": "13336", "35": "22328", "36": "22330",
    "38": "38928", "41": "22354", "43": "43883", "48": "22558", "49": "22544",
}
HEADER = ("group", "target", "tilt_deg", "usable_area_pct", "positive_gap_area_pct",
          "unresolved_target_area_pct", "mean_gap_mm", "union_pct", "continuous_pct",
          "surplus_pct", "uncertain_gap_pct", "individual_pct_by_source")


def read_stl(path):
    with path.open("rb") as stream:
        stream.seek(80)
        count = int.from_bytes(stream.read(4), "little")
    records = np.fromfile(path, dtype=STL, offset=84)
    if len(records) != count or not count or not np.all(np.isfinite(records["v"])):
        raise ValueError(f"Expected a binary STL at {path}")
    points = records["v"].reshape(-1, 3).astype(float)
    return points, np.arange(len(points), dtype=np.int64).reshape(-1, 3)


def samples(path):
    with np.load(path) as mesh:
        p, f = mesh["v"].astype(float), mesh["f"].astype(np.int64)
    a, b, c = p[f].transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    normals = np.zeros_like(p)
    np.add.at(normals, f, cross[:, None])
    length = np.linalg.norm(normals, axis=1)
    if np.any(length == 0) or not np.isfinite(length).all():
        raise ValueError("Undefined sample normal")
    mass = np.repeat(np.linalg.norm(cross, axis=1) / 6, 3)
    return p, normals / length[:, None], np.bincount(f.ravel(), mass, minlength=len(p))


def segments(hits, normals, axis, span):
    ordered = sorted(hits, key=lambda h: h[1])
    if len(ordered) % 2:
        return None
    depths = [hit[1] - span for hit in ordered]
    for i, (face, *_) in enumerate(ordered):
        sign = 1 if i % 2 else -1
        alignment = sign * (normals[face] @ axis)
        if not np.isfinite(alignment) or alignment <= 1e-6:
            return None
        if i and depths[i] - depths[i - 1] <= 1e-4:
            return None
    return list(zip(depths[::2], depths[1::2], strict=True))


def cast(path, p, n):
    v, f = read_stl(path)
    normals = igl.per_face_normals(v, f, np.zeros(3))
    tree = igl.AABB()
    tree.init(v, f)
    bound = np.maximum(abs(p - v.min(0)), abs(p - v.max(0)))
    span = 1.0 + np.linalg.norm(bound, axis=1).max()
    hits = tree.intersect_ray(v, f, p - n * span, n)
    return [segments(h, normals, u, span) for h, u in zip(hits, n, strict=True)]


def first_gap(intervals):
    if intervals is None:
        return np.nan
    for start, end in intervals:
        if end > 0:
            return max(0.0, start)
    return np.nan


def clipped(intervals, gap):
    if intervals is None:
        return []
    return [(max(a, 0), min(b, gap)) for a, b in intervals if b > 0 and a < gap]


def union_length(intervals):
    end = total = 0.0
    for a, b in sorted(intervals):
        total += max(0.0, b - max(end, a))
        end = max(end, b)
    return total


def attached_length(intervals):
    end = 0.0
    for a, b in sorted(intervals):
        if a > end:
            break
        end = max(end, b)
    return end


def upper_depth(intervals):
    return max((b for _, b in intervals), default=0.0)


def measure(intervals, w, gap, metric=union_length):
    lengths = np.array([metric(line) for line in intervals])
    return 100 * (lengths @ w) / (gap @ w)


def candidates(folder, ids, p, n, w, gap):
    by_id, rejected = {}, np.zeros(len(gap), dtype=bool)
    for code in ids.split():
        key = code if code.startswith("BP") else "FMA" + code
        hits = cast(folder / (key + ".stl"), p, n)
        rejected |= np.array([row is None for row in hits])
        by_id[key] = [clipped(row, g) for row, g in zip(hits, gap, strict=True)]
    union = [sum(rows, []) for rows in zip(*by_id.values(), strict=True)]
    values = {k: measure(x, w, gap) for k, x in by_id.items()}
    uncertain = 100 * (w[rejected] @ gap[rejected]) / (w @ gap)
    occupied = measure(union, w, gap)
    attached = measure(union, w, gap, attached_length)
    surplus = measure(union, w, gap, upper_depth) - occupied
    return [occupied, attached, surplus, uncertain], values


def tilt(n, angle):
    # Perturb directions about a local tangent to check sensitivity.
    if angle == 0:
        return n
    t = np.cross(n, np.eye(3)[np.argmin(abs(n), axis=1)])
    t /= np.linalg.norm(t, axis=1)[:, None]
    return np.cos(np.deg2rad(angle)) * n + np.sin(np.deg2rad(angle)) * t


def target_summary(hits, w):
    gap = np.array([first_gap(row) for row in hits])
    ok, mask = np.isfinite(gap), gap > 0
    ambiguous = np.array([row is None for row in hits])
    area = [100 * w[subset].sum() / w.sum() for subset in (ok, mask, ambiguous)]
    mean = np.average(gap[ok], weights=w[ok]) if ok.any() else None
    return gap, mask, [*area, mean]


def evaluate(root, code, target, angle):
    folder = root / "surface-muscles" / "stl"
    p, n, w = samples(root / "membranes-56" / "fitted" / (code + "-0.npz"))
    n = tilt(n, angle)
    hits = cast(folder / (target + ".stl"), p, n)
    gap, mask, summary = target_summary(hits, w)
    if not mask.any():
        return summary + [None] * 4, {}
    measures, values = candidates(folder, CASES[code], p[mask], n[mask], w[mask], gap[mask])
    return summary + measures, values


def formatted(summary, values):
    columns = ["" if x is None else f"{x:.3f}".rstrip("0").rstrip(".") for x in summary]
    pairs = [f"{k}={v:.3f}".rstrip("0").rstrip(".") for k, v in values.items()]
    return [*columns, " ".join(pairs)]


def run(root, angles):
    path = root / "surface-muscles" / "Revised-shortlist.csv"
    with path.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    for code in CASES:
        row = rows[int(code) - 1]
        if row["Right"] != "FMA" + TARGETS[code]:
            raise ValueError(f"Target ID mismatch for group {code}")
        for angle in angles:
            summary, values = evaluate(root, code, row["Right"], angle)
            yield [code, row["Muscle"], f"{angle:g}", *formatted(summary, values)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--angles", type=float, nargs="+", default=[0])
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(run(args.root, args.angles))
