"""Invoke the standalone CGAL whole-subtree remesher on an exact solid union."""

import subprocess
from itertools import islice

import numpy as np


def write_off(path, points, faces):
    with path.open("w", encoding="ascii") as stream:
        stream.write(f"OFF\n{len(points)} {len(faces)} 0\n")
        np.savetxt(stream, points, "%.17g")
        np.savetxt(stream, faces, "3 %d %d %d")


def read_off(path):
    with path.open(encoding="ascii") as stream:
        if stream.readline().strip() != "OFF":
            raise ValueError("Unexpected CGAL output header")
        nv, nf, _ = map(int, stream.readline().split())
        lines = (line for line in stream if line.strip())
        v = np.loadtxt(islice(lines, nv))
        f = np.loadtxt(islice(lines, nf), dtype=np.int32)
    if not (f[:, 0] == 3).all():
        raise ValueError("Expected a triangular wrap")
    return v, f[:, 1:]


def wrap_parameters(union, sites, ratio):
    if sites < 4 or not np.isfinite(ratio) or ratio <= 0:
        raise ValueError("A positive alpha ratio and at least four sites are required")
    edge = np.sqrt(2 * union.surface_area() / (np.sqrt(3) * sites))
    return edge * ratio, edge * 0.12


def wrap(regional, stage, union, sites, row, ratio):
    src, dst = stage / "input.off", stage / "wrapped.off"
    write_off(src, *regional.geometry(union))
    scale, offset = wrap_parameters(union, sites, ratio)
    row.update(alpha=scale, offset=offset)
    subprocess.run(
        [stage.parent / "subtree_wrap.exe", src, dst, str(scale), str(offset)], check=True
    )
    solid = regional.seed.solid(*read_off(dst))
    row["wrap_components"] = len(solid.decompose())
    if row["wrap_components"] != 1:
        raise ValueError("Subtree wrap has disconnected components")
    return regional.geometry(solid)
