"""Construct individual connected contours from padded hulls in metres."""

import ctypes
import math
import subprocess
from itertools import islice
from pathlib import Path

import numpy as np

from . import worker
from .parallelism import workers


def memory_budget():
    if not hasattr(ctypes, "windll"):
        return 2**31
    fields = (ctypes.c_uint64 * 8)()
    fields[0] = ctypes.sizeof(fields)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(fields)):
        raise OSError("Cannot determine available memory for guide voxelization")
    return min(fields[2], fields[4]) // 2


def grid(bounds, pitch, padding):
    low, high = bounds
    if not math.isfinite(pitch) or pitch <= 0 or not math.isfinite(padding):
        raise ValueError("Invalid voxel scale")
    margin = max(4, math.ceil(padding) + 1)
    origin = np.floor(low / pitch - margin) * pitch
    extent = np.ceil((high - origin) / pitch) + margin + 1
    if not np.all(np.isfinite(extent)) or np.any(extent > 2**31 - 1):
        raise ValueError("Guide grid is too large. Increase voxel pitch.")
    shape = tuple(map(int, extent))
    if min(shape) < 2 or math.prod(shape) * 64 > memory_budget():
        raise ValueError("Insufficient memory for this guide grid. Increase voxel pitch.")
    return shape, origin


def spacing_for(settings, multiplier):
    spacing = settings["edge"] / 1000 / math.sqrt(multiplier)
    if spacing <= 0:
        raise ValueError("Use a positive remeshing edge length.")
    return spacing


def parallelism(jobs, settings):
    """Leave half the voxel and remeshing budget for the other independent part."""
    if len(jobs) < 2 or workers(2) == 1:
        return 1
    budget = memory_budget() // 2
    for body, multiplier in jobs:
        bounds = np.reshape(body.bounding_box(), (2, 3))
        padding = settings["sigma"] * settings["radius"]
        shape, _ = grid(bounds, settings["pitch"] / 1000, padding)
        sites = body.surface_area() / spacing_for(settings, multiplier) ** 2
        if math.prod(shape) * 64 + sites * 512 > budget:
            return 1
    return 2


def contour(body, settings):
    import pyvista as pv

    vertices, faces = worker.module("regional_solid").geometry(body)
    pitch = settings["pitch"] / 1000
    bounds = vertices.min(0), vertices.max(0)
    size, start = grid(bounds, pitch, settings["sigma"] * settings["radius"])
    volume = pv.ImageData(dimensions=size, spacing=(pitch,) * 3, origin=start)
    mesh = pv.PolyData(vertices, np.column_stack((np.full(len(faces), 3), faces)))
    mask = mesh.voxelize_binary_mask(reference_volume=volume, foreground_value=1.0)
    mask[mask.active_scalars_name] = mask.active_scalars.astype(np.float32)
    field = mask.gaussian_smooth(std_dev=settings["sigma"], radius_factor=settings["radius"])
    return extract(field, settings["level"])


def extract(field, level):
    low, high = field.get_data_range()
    if not low < level < high:
        raise ValueError("Empty guide contour. Check the voxel pitch and contour level.")
    raw = field.contour([level], method="flying_edges", compute_normals=False)
    if not raw.n_cells or raw.connectivity().cell_data["RegionId"].max():
        raise ValueError("Voxelization changed guide component count. Check the voxel pitch.")
    return raw.clean()


def simplify(surface, count, settings):
    if count < 4:
        raise ValueError("Too few intermediate vertices. Increase guide density.")
    if surface.n_points > count:
        surface = surface.decimate(1 - count / surface.n_points, volume_preservation=True)
    if settings["iterations"]:
        surface = surface.smooth(n_iter=settings["iterations"], relaxation_factor=settings["relaxation"])
    return surface.points.astype("<f8"), surface.faces.reshape(-1, 4)[:, 1:].astype("<i4")


def write_off(path, vertices, faces):
    with path.open("w", encoding="ascii") as stream:
        stream.write(f"OFF\n{len(vertices)} {len(faces)} 0\n")
        np.savetxt(stream, vertices, "%.17g")
        np.savetxt(stream, faces, "3 %d %d %d")


def read_off(path):
    with path.open(encoding="ascii") as stream:
        if stream.readline().strip() != "OFF":
            raise ValueError("Invalid guide remesher output")
        nv, nf, _ = map(int, stream.readline().split())
        lines = (line for line in stream if line.strip())
        points = np.loadtxt(islice(lines, nv))
        faces = np.loadtxt(islice(lines, nf), dtype=np.int32)
    if points.shape != (nv, 3) or faces.shape != (nf, 4) or not (faces[:, 0] == 3).all():
        raise ValueError("Missing or non-triangular remeshed faces")
    return points, faces[:, 1:]


def regularize(folder, solid, spacing, quality):
    reg = worker.module("regional_solid")
    source, dest = folder / "before.off", folder / "after.off"
    write_off(source, *reg.geometry(solid))
    exe = Path.cwd() / "build/avbd-envelope/cuda-native/guide_isotropic.exe"
    args = [exe, source, dest, str(spacing), str(quality)]
    subprocess.run(args, check=True, timeout=120)
    return read_off(dest), solid.genus()


def checked_solid(geometry, genus):
    result = worker.module("regional_solid").seed.solid(*geometry)
    if len(result.decompose()) != 1 or genus != result.genus():
        raise ValueError("Guide topology changed during isotropic remeshing")
    return result


def remesh(folder, body, settings, multiplier, quality):
    reg = worker.module("regional_solid")
    area = body.surface_area()
    spacing = spacing_for(settings, multiplier)
    if area / (spacing * spacing) > memory_budget() / 512:
        raise ValueError("Insufficient remeshing memory. Increase edge length or reduce density.")
    count = round(area * (settings["density"] * 10000) * multiplier)
    raw = simplify(contour(body, settings), count, settings)
    solid = reg.seed.solid(*raw)
    if len(solid.decompose()) != 1:
        raise ValueError("Disconnected surface after guide simplification")
    return regularize(folder, solid, spacing, quality)
