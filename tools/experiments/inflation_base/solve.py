"""Fit a footprint and aligned target supplied as indexed meshes in millimetres."""
import argparse
import json
from pathlib import Path

import igl
import numpy as np
from fitting import fit_base
from quality import shell
from study import assess, details, integrity, metrics, write_base


def solve(a, f, p, g, out):
    fit = fit_base(a, f, p, g)
    info = dict(vertices=len(a), faces=len(f))
    info.update(integrity(fit, f))
    info.update(details(a, fit))
    info.update(metrics(a, f, p, g, fit))
    info["state"] = assess(info)
    out.mkdir(exist_ok=False, parents=True)
    write_base(out/"fit.npz", a, f, fit)
    export_surfaces(out, a, f, fit.base, fit.inflate(1.))
    (out/"quality.json").write_text(json.dumps(info, indent=2, allow_nan=False))
    return info


def export_surfaces(out, a, f, b, c):
    export(out/"footprint.obj", a, f)
    export(out/"base.obj", b, f)
    export(out/"inflated.obj", c, f)
    export(out/"shell.obj", *shell(b, c, f))


def export(path, vertices, faces):
    with path.open("w", encoding="ascii") as out:
        np.savetxt(out, vertices, fmt="v %.17g %.17g %.17g")
        np.savetxt(out, faces+1, fmt="f %d %d %d")
    v, f = igl.read_triangle_mesh(str(path))
    if not np.array_equal(faces, f) or not np.allclose(vertices, v, atol=1.e-9, rtol=0):
        raise ValueError(f"Index or position loss during OBJ export to {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("footprint", help="Open, indexed triangle patch oriented outward")
    parser.add_argument("reference", help="Aligned muscle mesh")
    parser.add_argument("output", type=Path, help="New results directory")
    args = parser.parse_args()
    a, f = igl.read_triangle_mesh(args.footprint)
    p, g = igl.read_triangle_mesh(args.reference)
    print(json.dumps(solve(a, f, p, g, args.output), indent=2))


if __name__ == "__main__":
    main()
