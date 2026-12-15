"""Sample labeled pre-voxel unions. Retained faces keep exact ancestral bits."""

import numpy as np

from . import guide_ancestry, hull_patch


def run_ids(mesh):
    cuts = np.asarray(mesh.run_index, dtype=np.int64)
    if cuts[0] or cuts[-1] != 3 * len(mesh.tri_verts) or np.any(cuts % 3):
        raise ValueError("Invalid Boolean triangle runs")
    return np.repeat(mesh.run_original_id, np.diff(cuts) // 3)


def exterior(unions):
    vertices, faces, owners = [], [], []
    offset = 0
    for solid in unions:
        mesh = solid.to_mesh64()
        vertices.append(mesh.vert_properties[:, :3])
        faces.append(mesh.tri_verts.astype(np.int64) + offset)
        owners.append(run_ids(mesh))
        offset += len(vertices[-1])
    return np.vstack(vertices), np.vstack(faces), np.concatenate(owners)


def samples(points, faces):
    used, inverse = np.unique(faces, return_inverse=True)
    centers = points[faces].mean(axis=1)
    return np.vstack((points[used], centers)), inverse.reshape(faces.shape)


def transfer(unions, supports, width, points, faces, row):
    import igl

    vertices, triangles, owners = exterior(unions)
    probes, corners = samples(points, faces)
    d2, hits, projected = igl.point_mesh_squared_distance(probes, vertices, triangles)
    if not np.isfinite(d2).all() or np.any(hits < 0):
        raise ValueError("Unmapped point on padded union")
    row["transfer_p95_mm"] = float(np.sqrt(np.quantile(d2, .95)) * 1000)
    labels = sample_masks(supports, width, owners[hits], projected)
    return labels[-len(faces):] | np.bitwise_or.reduce(labels[corners], axis=1)


def sample_masks(supports, width, ids, points):
    labels = np.zeros((len(points), width), dtype="<u8")
    for key in np.unique(ids):
        selected = ids == key
        support = supports[key]
        if isinstance(support, int):
            labels[selected, support // 64] = np.uint64(1 << (support % 64))
        elif isinstance(support, frozenset):
            for slot in support:
                labels[selected, slot // 64] |= np.uint64(1 << (slot % 64))
        else:
            bits = hull_patch.projected_masks(points[selected], support)
            labels[selected, :bits.shape[1]] = bits
    return labels


def checked_faces(stage):
    faces = guide_ancestry.faces(stage / "seed")
    old = np.fromfile(stage / "seed/old-faces.bin", "<i4")
    validated = guide_ancestry.faces(stage / "validated")
    if len(old) != len(faces) or not np.array_equal(faces, validated):
        raise ValueError("Lost regional face correspondence")
    return faces, old


def record(stage, parent, unions, supports, last, report):
    faces, old = checked_faces(stage)
    seed = stage / "seed"
    points = np.fromfile(seed / "latest.bin", "<f8").reshape(-1, 3)
    width = last // 64 + 1
    labels = np.zeros((len(faces), width), dtype="<u8")
    added = old < 0
    if added.any():
        labels[added] = transfer(unions, supports, width, points, faces[added], report)
    if parent:
        guide_ancestry.inherit(parent, seed, faces, old, labels)
    validate(labels, last)
    guide_ancestry.record_vertices(stage, parent, last)
    np.save(stage / guide_ancestry.FILE, labels, allow_pickle=False)


def validate(labels, last):
    if np.any(labels[:, -1] >> np.uint64(last % 64 + 1)):
        raise ValueError("Contribution outside physical input range")
    if not labels.any(axis=1).all():
        raise ValueError("Face missing all SCP contributors")
