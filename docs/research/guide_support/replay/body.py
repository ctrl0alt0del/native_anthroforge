"""Measured carrier-to-guide bindings. Use the supplied mm checkpoints and original STLs."""

import argparse
import csv
import sys
from pathlib import Path
from time import perf_counter

import igl
import numpy as np
from geometry import length
from reconcile import Binding, Review, normals, propose, screen
from transforms import mapping

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gap_probe

CASES = (("38934", "38928", 4), ("22332", "22330", 4), ("9756", "13398", 1))
NAMES = ("support", "target", "edit", "rows", "new", "lost", "unresolved", "rms_mm",
         "max_mm", "max_slip_mm", "endpoint", "capture_ms", "map_ms", "screen_ms")


def read(root, number, key):
    with np.load(root / f"membranes-56/g{number}.npz") as m:
        p, f = m["v"].astype(float), m["f"].astype(np.int64)
    raw, _ = gap_probe.read_stl(source(root, key))
    vertices, indices = np.unique(raw, axis=0, return_inverse=True)
    return p, f, vertices, indices.reshape(-1, 3)


def source(root, key):
    return root / f"surface-muscles/stl/FMA{key}.stl"


def crossing(hits, normal, axis):
    """Classify forward crossings by winding. Odd and outward first means inside."""
    ordered = sorted(hits, key=lambda h: h[1])
    for k, (face, t, *_) in enumerate(ordered):
        sign = 1 if (len(ordered) - k) % 2 else -1
        if not sign * (normal[face] @ axis) > 1e-6:
            raise Review("Nonalternating or grazing hit")
        if t < 1e-5 or (k and t - ordered[k - 1][1] < 1e-4):
            raise Review("Near-coincident intersections")
    return ordered[0] if len(ordered) % 2 else None


def collect(rows, hits, normals, axes):
    selected, ambiguous = [], []
    for i, ray in zip(rows, hits, strict=True):
        try:
            hit = crossing(ray, normals, axes[i])
        except Review:
            ambiguous.append(i)
            continue
        if hit is not None:
            face, _, u, v = hit
            selected.append((i, face, 1 - u - v, u, v))
    return np.asarray(selected).reshape(-1, 5), ambiguous


class Index:
    def __init__(self, vertices, triangles):
        self.v, self.f = vertices, triangles
        self.low, self.high = vertices.min(0), vertices.max(0)
        self.tree = igl.AABB()
        self.tree.init(vertices, triangles)
        self.n = igl.per_face_normals(vertices, triangles, np.zeros(3))

    def bind(self, p, axis):
        rows = np.flatnonzero(((p >= self.low) & (p <= self.high)).all(1))
        if not rows.size:
            return Binding(rows, self.f[:0], np.empty((0, 3))), []
        hits = self.tree.intersect_ray(self.v, self.f, p[rows], axis[rows])
        picks, ambiguous = collect(rows, hits, self.n, axis)
        ids, faces = picks[:, :2].astype(int).T
        return Binding(ids, self.f[faces], picks[:, 2:]), ambiguous


def bind(p, axis, vertices, triangles):
    return Index(vertices, triangles).bind(p, axis)


def twist(points, pivot):
    local = points - pivot
    angle = np.radians(.04 * local[:, 2])
    x, y, z = local.T
    a = x * np.cos(angle) - y * np.sin(angle)
    b = x * np.sin(angle) + y * np.cos(angle)
    return pivot + np.column_stack((a, b, z))


def changes(base, donor, number):
    pivot = donor.mean(0)
    for edit in ("rest", "move", "scale", "widen", "slide", "twist", "return"):
        if edit == "twist":
            yield edit, twist(base, pivot), twist(donor, pivot), None
        else:
            a, b = mapping(edit, pivot, number)
            yield edit, a.apply(base), b.apply(donor), (a, b)


def median_time(operation, repeats):
    times = []
    for _ in range(repeats):
        start = perf_counter()
        result = operation()
        times.append(1000 * (perf_counter() - start))
    return result, np.median(times)


def error(p, n, old, new, vertices):
    fixed = old.resolve(p, vertices)
    diff = np.zeros_like(p)
    diff[old.rows] = fixed.motion
    diff[new.rows] -= new.resolve(p, vertices).motion
    distances = length(diff[np.union1d(old.rows, new.rows)])
    slip = length(np.cross(fixed.motion, n[old.rows]))
    lost = len(np.setdiff1d(old.rows, new.rows))
    gained = len(np.setdiff1d(new.rows, old.rows))
    rms = np.sqrt(np.mean(distances**2)) if len(distances) else 0.
    return gained, lost, rms, distances.max(initial=0), slip.max(initial=0)


def endpoint(p, f, n, fixed):
    start = perf_counter()
    try:
        out = propose(p, n, [fixed])
        screen(p, f, out)
        state = "screened"
    except Review as ex:
        state = str(ex)
    return state, 1000 * (perf_counter() - start)


def compare(edit, p, f, vertices, tri, old):
    n = normals(p, f)
    fresh, capture_time = median_time(lambda: bind(p, n, vertices, tri), 3)
    new, bad = fresh
    field, map_time = median_time(lambda: old.resolve(p, vertices), 31)
    gain, lost, rms, worst, slip = error(p, n, old, new, vertices)
    state, check_time = endpoint(p, f, n, field)
    metrics = [gain, lost, len(bad), rms, worst, slip, state]
    return [edit, len(old.rows), *metrics, capture_time, map_time, check_time]


def trial(root, key, target, number):
    p, f, vertices, tri = read(root, number, key)
    capture, _ = bind(p, normals(p, f), vertices, tri)
    for edit, base, donor, _ in changes(p, vertices, number):
        yield [key, target, *compare(edit, base, f, donor, tri, capture)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(NAMES)
    for case in CASES:
        for row in trial(args.root, *case):
            writer.writerow([round(x, 6) if isinstance(x, float) else x for x in row])


if __name__ == "__main__":
    main()
