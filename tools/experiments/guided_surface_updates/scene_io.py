"""Read frozen worker inputs for independent inspection and replay preparation."""

import struct
from pathlib import Path

import numpy as np


def read_meshes(path):
    result = []
    with Path(path).open("rb") as stream:
        (count,) = struct.unpack("<i", stream.read(4))
        for _ in range(count):
            vertices, faces = struct.unpack("<ii", stream.read(8))
            xyz = np.frombuffer(stream.read(vertices * 24), dtype="<f8").reshape(-1, 3).copy()
            ids = np.frombuffer(stream.read(faces * 12), dtype="<i4").reshape(-1, 3).copy()
            result.append((xyz, ids))
    return result


def tissue_paths(folder):
    lines = (folder / "audit-list.txt").read_text().splitlines()
    return [folder / "muscle.bin", *map(Path, lines[3::2])]


def read_shell(folder):
    return (
        np.fromfile(folder / "latest.bin", dtype="<f8").reshape(-1, 3),
        np.fromfile(folder / "faces.bin", dtype="<i4").reshape(-1, 3),
    )
