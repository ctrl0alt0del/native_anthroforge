"""Reindex a private warm checkpoint after a validated change in guide topology."""

import os
from pathlib import Path

import numpy as np

from . import guide_ancestry


def metrics(parent, vertices, faces, mapping):
    previous = np.fromfile(parent/"faces.bin", "<i4").reshape(-1, 3)
    values = np.fromfile(parent/"edge-metrics.bin", "<f8").reshape(-1, 3)
    lookup = {tuple(sorted(f)): i for i, f in enumerate(previous)}
    triangles = vertices[faces]
    edges = np.roll(triangles, 1, axis=1)-np.roll(triangles, -1, axis=1)
    result = np.linalg.norm(edges, axis=2)
    for i, face in enumerate(mapping[faces]):
        index = lookup.get(tuple(sorted(face)))
        if index is not None:
            order = (previous[index][None, :] == face[:, None]).argmax(axis=1)
            result[i] = values[index, order]
    return result


def buffers(parent, path):
    v = np.fromfile(path/"positions.bin", "<f8").reshape(-1, 3)
    f = np.fromfile(path/"faces.bin", "<i4").reshape(-1, 3)
    ids = np.load(path/"parent_vertices.npy", allow_pickle=False)
    old = np.fromfile(parent/"latest.bin", "<f8").reshape(-1, 3)
    kept = ids >= 0
    if not np.allclose(old[ids[kept]], v[kept], atol=1e-12, rtol=0):
        raise ValueError("Fill checkpoint lost its preceding material.")
    velocity = np.zeros_like(v)
    velocity[kept] = np.fromfile(parent/"checkpoint-velocity.bin", "<f8").reshape(-1,3)[ids[kept]]
    return {"latest.bin": v, "faces.bin": f, "checkpoint-velocity.bin": velocity,
            "edge-metrics.bin": metrics(parent, v, f, ids), "checkpoint-contacts.bin": np.empty(0)}


def write(target, data):
    # Resume files can be hard linked to other checkpoints. Always replace the directory entry.
    temp = Path(str(target)+".partial")
    data.tofile(temp)
    os.replace(temp, target)


def apply_fill(parent, path):
    warm = parent/"solve/relaxation"
    for key, data in buffers(warm, path).items():
        write(warm/key, data)
        if key in ("latest.bin", "faces.bin"):
            write(parent/"validated"/key, data)
    for source, name in (("vertex_origins", guide_ancestry.ORIGINS),
                         ("face_contributors", guide_ancestry.FILE)):
        data = np.load(path/(source+".npy"), allow_pickle=False)
        temp = parent/(name+".partial.npy")
        np.save(temp, data, allow_pickle=False)
        os.replace(temp, parent/name)
