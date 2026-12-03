"""Transport source state onto an audited copied surface, rebuilding local contact history."""

from dataclasses import dataclass

import numpy as np

from .seams import Declined

# Layout of afcuda::Force in the release CUDA worker.
FORCE = np.dtype([("kind", "<i4"), ("ids", "<i4", 4), ("key", "<i4", 5), ("payload", "<f8", 11)])
FLIP = np.array([1.0, -1.0, 1.0])


@dataclass
class Graft:
    vertices: np.ndarray
    faces: np.ndarray
    retained: np.ndarray
    donor: np.ndarray
    pieces: list
    used: np.ndarray
    removed: np.ndarray
    new_count: int


def compact(v, f, removed, copied, origins, pieces):
    retained = np.setdiff1d(np.arange(len(f)), removed)
    faces = np.vstack((f[retained], copied))
    used, inverse = np.unique(faces, return_inverse=True)
    mesh = np.vstack((v, v * FLIP))[used]
    return Graft(
        mesh,
        inverse.reshape(-1, 3).astype("<i4"),
        retained,
        origins,
        pieces,
        used,
        removed,
        len(copied),
    )


def metric_points(lengths):
    a, b, c = lengths[2], lengths[1], lengths[0]
    x = (a * a + b * b - c * c) / (2 * a)
    y = np.sqrt(max(0.0, (b - x) * (b + x)))
    if y <= 0:
        raise Declined("invalid donor rest metric")
    return np.array([[0.0, 0.0], [a, 0.0], [x, y]])


def copy_metrics(path, graft, out):
    old = np.fromfile(path / "edge-metrics.bin", "<f8").reshape(-1, 3)
    new = old[graft.donor, ::-1].copy()
    for i, bary in graft.pieces:
        uv = bary @ metric_points(new[i])
        new[i] = np.linalg.norm(np.roll(uv, -1, axis=0) - np.roll(uv, -2, axis=0), axis=1)
    np.vstack((old[graft.retained], new)).tofile(out / "edge-metrics.bin")


def rekey(forces):
    ids, keys = forces["ids"], forces["key"]
    keys[:, 0] = forces["kind"]
    fv = forces["kind"] == 0
    keys[fv, 1] = ids[fv, 0]
    keys[fv, 2:] = np.sort(ids[fv, 1:], axis=1)
    a, b = np.sort(ids[~fv, :2], axis=1), np.sort(ids[~fv, 2:], axis=1)
    swap = (a[:, 0] > b[:, 0]) | ((a[:, 0] == b[:, 0]) & (a[:, 1] > b[:, 1]))
    keys[~fv, 1:3] = np.where(swap[:, None], b, a)
    keys[~fv, 3:] = np.where(swap[:, None], a, b)
    return forces[np.lexsort(keys.T[::-1])]


def contact_map(graft, v, f, bone_vertices):
    mapping = np.arange(len(v) + bone_vertices) + len(graft.vertices) - len(v)
    mapping[: len(v)] = -1
    kept = graft.used < len(v)
    mapping[graft.used[kept]] = np.flatnonzero(kept)
    dirty = np.unique(f[graft.removed])
    mapping[dirty] = -1
    return mapping


def remap_contacts(path, graft, v, f, out, bone_vertices):
    forces = np.fromfile(path / "checkpoint-contacts.bin", FORCE)
    ids = forces["ids"]
    if ids.size and (ids.min() < 0 or ids.max() >= len(v) + bone_vertices):
        raise ValueError("Contact ID outside source checkpoint")
    changed = contact_map(graft, v, f, bone_vertices)[ids]
    valid = np.all(changed >= 0, axis=1)
    forces = forces[valid]
    forces["ids"] = changed[valid]
    rekey(forces).tofile(out / "checkpoint-contacts.bin")
    return dict(
        source_contacts=len(ids), saved_contacts=len(forces), cleared_contacts=int(sum(~valid))
    )


def write_state(stage, out, graft, v, f, bone_vertices):
    path = stage / "solve/relaxation"
    vel = np.fromfile(path / "checkpoint-velocity.bin", "<f8").reshape(len(v), 3)
    np.vstack((vel, vel * FLIP))[graft.used].tofile(out / "checkpoint-velocity.bin")
    copy_metrics(path, graft, out)
    return remap_contacts(path, graft, v, f, out, bone_vertices)


def copy_attribution(source, dest, graft, idx):
    flags = np.load(source / "guide-contributors.npy")
    # Attribute the counterpart itself and the actual parent under its seam.
    model = np.zeros((graft.new_count, flags.shape[1]), dtype=flags.dtype)
    model[:, (idx + 1) // 64] = np.uint64(1 << ((idx + 1) % 64))
    inherited = np.zeros((len(graft.vertices), flags.shape[1]), dtype=flags.dtype)
    for corners in graft.faces[: len(graft.retained)].T:
        np.bitwise_or.at(inherited, corners, flags[graft.retained])
    for corners in graft.faces[len(graft.retained) :].T:
        model |= inherited[corners]
    np.save(dest / "guide-contributors.npy", np.vstack((flags[graft.retained], model)))
