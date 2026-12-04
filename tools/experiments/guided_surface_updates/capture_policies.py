"""Experimental capture policies; no application defaults or contributor rules change."""

import numpy as np
from nearby_frames import bindings, world_vertices
from scipy.spatial import cKDTree

from anthroforge.application.guide_attachment_capture import combined
from anthroforge.native import point_attachments

FRAME_FIELDS = ("point_ids", "targets", "bindings", "weights", "references")


def frame_batch(arrays):
    return {key: arrays[key] for key in FRAME_FIELDS}


def anchors(arrays, sources):
    output = np.empty((len(arrays["targets"]), 3))
    for target, source in enumerate(sources):
        selected = arrays["targets"] == target
        records = arrays["bindings"][selected]
        corners = world_vertices(source)[records[:, :3].astype(int)]
        output[selected] = np.einsum("nkj,nk->nj", corners, records[:, 3:6])
    return output


def relative_weights(arrays, sources, power):
    if not np.isfinite(power) or power <= 0:
        raise ValueError("Falloff power must be positive.")
    distances = np.linalg.norm(anchors(arrays, sources) - arrays["references"], axis=1)
    nearest = np.full(len(arrays["vertices"]), np.inf)
    np.minimum.at(nearest, arrays["point_ids"], distances)
    weights = np.divide(nearest[arrays["point_ids"]], distances,
                        out=np.ones(len(distances)), where=distances > 0) ** power
    assert np.isfinite(weights).all() and np.all((weights >= 0) & (weights <= 1))
    return arrays | dict(weights=weights)


def global_closest(engine, sources, template):
    handles, frames = [s.mesh.handle for s in sources], [s.frame for s in sources]
    points = template["vertices"]
    targets, records = point_attachments.capture(engine, handles, frames, points)
    restored = point_attachments.resolve(engine, handles, frames, targets, records)
    assert np.max(np.abs(restored[:, [3, 7, 11]] - points)) < 1e-10
    return template | dict(point_ids=np.arange(len(points)), targets=targets,
                           bindings=records, weights=np.ones(len(points)), references=points)


def vertex_cloud(sources):
    positions, targets, indices = [], [], []
    for target, source in enumerate(sources):
        used = np.unique(source.mesh.array(3))
        positions.append(world_vertices(source)[used])
        targets.append(np.full(len(used), target, np.int32))
        indices.append(used)
    return dict(positions=np.vstack(positions), targets=np.concatenate(targets),
                indices=np.concatenate(indices))


def radius_pairs(cloud, arrays, radius):
    groups = cKDTree(cloud["positions"]).query_ball_point(
        arrays["vertices"], radius, eps=0, return_sorted=True
    )
    counts = np.fromiter(map(len, groups), np.int64)
    ids = np.repeat(np.arange(len(groups)), counts)
    vertices = np.concatenate(groups).astype(np.int64)
    return ids, vertices


def distinct_neighbors(cloud, arrays, sources, pairs):
    ids, vertices = pairs
    primary = anchors(arrays, sources)
    same_bone = arrays["targets"][ids] == cloud["targets"][vertices]
    same_anchor = np.linalg.norm(primary[ids] - cloud["positions"][vertices], axis=1) <= 1e-10
    keep = ~(same_bone & same_anchor)
    return ids[keep], vertices[keep]


def vertex_batch(engine, source, target, ids, vertices, arrays, weights):
    points = arrays["vertices"][ids]
    records, error = bindings(engine, source, vertices, points)
    batch = dict(point_ids=ids, targets=np.full(len(ids), target, np.int32),
                 bindings=records, weights=weights, references=points)
    return batch, error


def capture_neighbors(engine, sources, arrays, cloud, pairs, weights, make_batch=vertex_batch):
    ids, vertices = pairs
    owners = cloud["targets"][vertices]
    batches, errors = [frame_batch(arrays)], []
    for target in np.unique(owners):
        selected = (owners == target) & (weights > 0)
        if not selected.any():
            continue
        batch, error = make_batch(engine, sources[target], target, ids[selected],
                                  cloud["indices"][vertices[selected]], arrays, weights[selected])
        batches.append(batch)
        errors.append(error)
    return arrays | combined(batches), max(errors, default=0)


def global_nearby(engine, sources, arrays, cloud, radius, power=1, gain=1,
                  make_batch=vertex_batch):
    if not np.isfinite([radius, power, gain]).all() or min(radius, power, gain) <= 0:
        raise ValueError("Radius, falloff power and gain must be positive.")
    pairs = distinct_neighbors(cloud, arrays, sources, radius_pairs(cloud, arrays, radius))
    ids, vertices = pairs
    distances = np.linalg.norm(cloud["positions"][vertices] - arrays["vertices"][ids], axis=1)
    weights = gain * np.maximum(0, 1 - distances / radius) ** power
    output, error = capture_neighbors(engine, sources, arrays, cloud, pairs, weights, make_batch)
    different = cloud["targets"][vertices] != arrays["targets"][ids]
    return output, dict(capture_error=error, added=len(ids), radius=radius, power=power,
                        other_bone_frames=int(different.sum()), gain=gain)


def statistics(arrays):
    points = len(arrays["vertices"])
    counts = np.bincount(arrays["point_ids"], minlength=points)
    sums = np.bincount(arrays["point_ids"], weights=arrays["weights"], minlength=points)
    return dict(vertices=points, frames=len(arrays["targets"]), max_frames=int(counts.max()),
                max_weight_sum=float(sums.max()), mean_weight_sum=float(sums.mean()),
                zero_weight_frames=int(np.count_nonzero(arrays["weights"] == 0)))
