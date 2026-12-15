"""Transport physical contributor sets through the enclosure solver's exact ancestry."""

from pathlib import Path
from typing import Any

import numpy as np

ORIGINS = "guide-origins.npy"
FILE = "guide-contributors.npy"


def faces(path: Path) -> Any:
    return np.fromfile(path / "faces.bin", "<i4").reshape(-1, 3)


def record(folder: Path, previous: Path | None, index: int) -> None:
    seed, accepted = folder / "seed", folder / "validated"
    triangles = faces(seed)
    if not np.array_equal(triangles, faces(accepted)):
        raise ValueError("SCP solver changed seed face ordering without material correspondence.")
    owners = np.zeros((len(triangles), 1 + index // 64), dtype="<u8")
    old = np.fromfile(seed / "old-faces.bin", "<i4")
    if len(old) != len(triangles):
        raise ValueError("Incomplete enclosure face ancestry.")
    owners[old < 0, index // 64] = np.uint64(1 << (index % 64))
    if previous is not None:
        inherit(previous, seed, triangles, old, owners)
    record_vertices(folder, previous, index)
    np.save(folder / FILE, owners, allow_pickle=False)


def inherit(previous: Path, seed: Path, triangles: Any, old: Any, owners: Any) -> None:
    parent = np.load(previous / FILE, allow_pickle=False)
    parent_faces = faces(previous / "validated")
    count = parent.shape[1]
    kept = old >= 0
    owners[kept, :count] = parent[old[kept]]
    vertices = np.fromfile(seed / "old-vertices.bin", "<i4")
    incident = np.zeros((int(parent_faces.max()) + 1, count), dtype="<u8")
    for corner in parent_faces.T:
        np.bitwise_or.at(incident, corner, parent)
    for corner in vertices[triangles].T:
        seam = ~kept & (corner >= 0)
        owners[seam, :count] |= incident[corner[seam]]


def record_vertices(folder, previous, source):
    seed = folder / "seed"
    xyz = np.fromfile(seed / "latest.bin", "<f8").reshape(-1, 3)
    if not np.isfinite(xyz).all():
        raise ValueError("Invalid material seed.")
    origins = np.empty((len(xyz), 4), dtype="<u8")
    origins[:, 0] = source + 1
    origins[:, 1:] = (xyz + 0.).view("<u8")
    if previous is not None:
        parents = np.fromfile(seed / "old-vertices.bin", "<i4")
        inherited = np.load(previous / ORIGINS, allow_pickle=False)
        origins[parents >= 0] = inherited[parents[parents >= 0]]
    np.save(folder / ORIGINS, origins, allow_pickle=False)
