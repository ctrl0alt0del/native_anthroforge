"""Transport physical contributor sets through the enclosure solver's exact ancestry."""

from pathlib import Path
from typing import Any

import numpy as np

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
