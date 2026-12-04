"""Experimental triangle-center anchors using the existing surface-frame calculation."""

import numpy as np
from nearby_frames import capture_offsets, world_vertices


def face_cloud(sources):
    positions, targets, indices = [], [], []
    for target, source in enumerate(sources):
        triangles = source.mesh.array(3)
        positions.append(world_vertices(source)[triangles].mean(axis=1))
        targets.append(np.full(len(triangles), target, np.int32))
        indices.append(np.arange(len(triangles), dtype=np.int32))
    return dict(positions=np.vstack(positions), targets=np.concatenate(targets),
                indices=np.concatenate(indices))


def bindings(engine, source, faces, points):
    records = np.zeros((len(faces), 28))
    records[:, :3] = source.mesh.array(3)[faces]
    records[:, 3:6] = 1 / 3
    return capture_offsets(engine, source, records, points)


def face_batch(engine, source, target, ids, faces, arrays, weights):
    points = arrays["vertices"][ids]
    records, error = bindings(engine, source, faces, points)
    batch = dict(point_ids=ids, targets=np.full(len(ids), target, np.int32),
                 bindings=records, weights=weights, references=points)
    return batch, error
