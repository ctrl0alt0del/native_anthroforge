"""Audit translations on the pinned graph inventory at the current Prepare and Shape defaults."""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import igl
import numpy as np

from anthroforge.application import graph_editor, graph_editor_preparation, graph_preparation
from anthroforge.application import graph_editor_shape as shape
from anthroforge.native import bone_skin
from anthroforge.native.mesh import GeometryEngine


def assets(inventory):
    engine = GeometryEngine()
    manifest = Path(__file__).with_name("graph_inventory.json")
    for entry in json.loads(manifest.read_text("utf-8"))["bones"]:
        path = inventory / (entry["fma"] + ".stl")
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Inventory checksum mismatch for {path}")
        session, state = graph_editor.start(engine, path, graph_preparation.ImportSettings(0.001))
        yield entry["bone"], graph_editor_preparation.extract(session, state)


def direction(rng):
    v = rng.normal(size=3)
    return v / np.linalg.norm(v)


class Audit:
    def __init__(self, state):
        self.state = state
        rest = state.document.shape.rest
        self.faces = np.asarray(rest.triangles, dtype=np.int64)
        self.points = state.built.arrays["control_points"]
        self.active = np.flatnonzero(
            igl.winding_number(rest.vertices, self.faces, self.points) > 0.5
        )
        self.span = np.linalg.norm(np.ptp(state.document.preparation.working.vertices, axis=0))
        self.original = bone_skin.Binding(state.built, rest.vertices, rest.sources)

    def check(self, values):
        result = shape.preview(self.state, values)
        targets = self.points + values[:, :3]
        w = igl.winding_number(result, self.faces, targets[self.active])
        if not np.isfinite(result).all() or not np.all(w > 0.5):
            raise AssertionError(f"Invalid enclosure for {values.tolist()}")
        return result

    def singles(self):
        axes = self.state.binding.axes()
        for i in self.active:
            for k, axis in enumerate(axes[i], 1):
                for sign in (-1, 1):
                    for size in (0.05, 0.1, 0.2, 1.0):
                        d = sign * axis * size * self.span
                        values = shape.moved(self.state, i, d)
                        old = self.original.deform(values)
                        q = (self.points[i] + d).reshape(1, 3)
                        before = igl.winding_number(old, self.faces, q)[0]
                        self.check(values)
                        yield i, sign * k, size, before

    def pair(self, rng, size):
        i, j = rng.choice(self.active, 2, replace=False)
        u, v = direction(rng), direction(rng)
        values = shape.moved(self.state, i, size * self.span * u)
        first = self.check(values)
        values[j, :3] = self.span * 1e-6 * v
        second = self.check(values)
        values[j, :3] = self.span * size * v
        self.check(values)
        return i, j, size, np.linalg.norm(second - first, axis=1).max() / self.span

    def pairs(self, rng):
        for size in (0.025, 0.1, 0.2):
            for _ in range(20):
                yield self.pair(rng, size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--pairs", action="store_true")
    args = parser.parse_args()
    rng = np.random.default_rng(1805)
    fields = "second size jump_ratio" if args.pairs else "axis size original_winding"
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["bone", "control", *fields.split()])
    for name, state in assets(args.inventory):
        audit = Audit(state)
        print(name, len(audit.active), "of", len(audit.points), "inside at rest", file=sys.stderr)
        for row in audit.pairs(rng) if args.pairs else audit.singles():
            writer.writerow([name, *row])


if __name__ == "__main__":
    main()
