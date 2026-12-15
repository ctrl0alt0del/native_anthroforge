"""Join disjoint replacements against one immutable indexed parent surface."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import guide_ancestry, worker


class IncompatiblePatches(ValueError):
    """The ordinary sequential enclosure must resolve these replacements."""


@dataclass
class Patch:
    extra: np.ndarray
    added: np.ndarray
    vertices: np.ndarray
    removed: np.ndarray
    member: int


def verified_faces(parent, actual):
    rotations = [np.all(np.roll(parent, offset, axis=1) == actual, axis=1) for offset in range(3)]
    if not np.logical_or.reduce(rotations).all():
        raise IncompatiblePatches("Retained parent faces changed connectivity or winding.")


def capture(seed, parent, member):
    points, faces = worker.module("bubble_report").arrays(seed)
    vertices = np.fromfile(seed / "old-vertices.bin", "<i4")
    origins = np.fromfile(seed / "old-faces.bin", "<i4")
    kept = origins >= 0
    old = vertices >= 0
    if not np.array_equal(points[old], parent[0][vertices[old]]):
        raise IncompatiblePatches("The proposed edit moves retained parent vertices.")
    if len(np.unique(vertices[old])) != old.sum() or len(np.unique(origins[kept])) != kept.sum():
        raise IncompatiblePatches("Parent ancestry is ambiguous.")
    verified_faces(parent[1][origins[kept]], vertices[faces[kept]])
    removed = np.setdiff1d(np.arange(len(parent[1])), origins[kept])
    return Patch(points[~old], faces[~kept], vertices, removed, member)


def keep_faces(parent, patches):
    removed = np.concatenate([p.removed for p in patches])
    if len(removed) != len(np.unique(removed)):
        raise IncompatiblePatches("Multiple extrusions replace the same parent face.")
    return np.setdiff1d(np.arange(len(parent[1])), removed)


def join(seed, parent, patches):
    kept = keep_faces(parent, patches)
    vertices, faces = [parent[0]], [parent[1][kept]]
    for patch in patches:
        mapping = patch.vertices.copy()
        mapping[mapping < 0] = sum(map(len, vertices)) + np.arange(len(patch.extra))
        vertices.append(patch.extra)
        faces.append(mapping[patch.added])
    origins = write_seed(seed, vertices, faces, kept)
    return origins, np.repeat([p.member for p in patches], [len(p.added) for p in patches])


def write_seed(seed, vertices, faces, kept):
    used, compact = np.unique(np.vstack(faces), return_inverse=True)
    origins = np.concatenate((kept, np.full(compact.size // 3 - len(kept), -1)))
    seed.mkdir()
    np.vstack(vertices)[used].astype("<f8").tofile(seed / "latest.bin")
    compact.reshape(-1, 3).astype("<i4").tofile(seed / "faces.bin")
    worker.module("local_skin_seed").ancestry(
        seed, np.where(used < len(vertices[0]), used, -1), origins
    )
    return origins


def provenance(stage, previous, origins, generated, last):
    seed = Path(stage, "seed")
    triangles = guide_ancestry.faces(seed)
    if not np.array_equal(triangles, guide_ancestry.faces(stage / "validated")):
        raise ValueError("The solver changed the accepted triangle ordering.")
    owners = np.zeros((len(origins), last // 64 + 1), dtype="<u8")
    owners[np.flatnonzero(origins < 0), generated // 64] = np.left_shift(
        np.uint64(1), generated.astype("uint64") % 64
    )
    guide_ancestry.inherit(previous, seed, triangles, origins, owners)
    guide_ancestry.record_vertices(stage, previous, last)
    np.save(stage / guide_ancestry.FILE, owners, allow_pickle=False)
