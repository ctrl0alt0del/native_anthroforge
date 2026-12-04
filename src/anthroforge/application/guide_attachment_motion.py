"""Common rigid motion of physical supports, relative to the immutable capture."""

from typing import Any

import numpy as np

from anthroforge.native import point_attachments

from .skin_avbd_capture import identity


def rigid(before: Any, after: Any) -> Any:
    a, b = before.mean(axis=0), after.mean(axis=0)
    left, _, right = np.linalg.svd((after - b).T @ (before - a))
    left[:, -1] *= np.linalg.det(left @ right)
    frame = np.eye(4)
    frame[:3, :3] = left @ right
    frame[:3, 3] = b - frame[:3, :3] @ a
    return frame


def resolved_samples(request: Any, source: Any, records: Any) -> Any:
    frames = point_attachments.resolve(
        request.engine,
        [source.mesh.handle],
        [source.frame],
        np.zeros(len(records), np.int32),
        records,
        request.cancel,
    )
    return frames.reshape(-1, 4, 4)[:, :3, 3]


def fitted_source(request: Any, asset: Any, index: int, source: Any) -> Any:
    arrays = asset.arrays
    indices = np.flatnonzero(arrays["targets"] == index)
    if not len(indices):
        return None
    rows = indices[np.linspace(0, len(indices) - 1, min(32, len(indices)), dtype=int)]
    records = np.ascontiguousarray(arrays["bindings"][rows])
    before = arrays.get("references", arrays["vertices"])[rows]
    after = resolved_samples(request, source, records)
    if np.linalg.matrix_rank(before - before.mean(axis=0)) < 2:
        return translation((after - before).mean(axis=0))
    return rigid(before, after)


def translation(offset: Any) -> Any:
    frame = np.eye(4)
    frame[:3, 3] = offset
    return frame


def pose_motion(before: Any, after: Any) -> Any:
    relative = after[:3, :3] @ np.linalg.inv(before[:3, :3])
    left, _, right = np.linalg.svd(relative)
    left[:, -1] *= np.linalg.det(left @ right)
    frame = np.eye(4)
    frame[:3, :3] = left @ right
    frame[:3, 3] = after[:3, 3] - frame[:3, :3] @ before[:3, 3]
    return frame


def source_motions(request: Any, asset: Any, info: Any) -> Any:
    current = {identity(row.identity): row for row in request.capture.sources}
    for index, record in enumerate(info["sources"]):
        source = current[record["key"]]
        if "frame" in record:
            baseline = np.asarray(record["frame"]).reshape(4, 4)
            yield pose_motion(baseline, np.asarray(source.frame).reshape(4, 4))
        else:
            frame = fitted_source(request, asset, index, source)
            if frame is not None:
                yield frame


def landmarks(points: Any) -> Any:
    span = max(float(np.ptp(points, axis=0).max()), 1e-6)
    return points.mean(axis=0) + np.vstack((-np.eye(3), np.eye(3))) * span


def common(request: Any, asset: Any, info: Any) -> Any:
    if info["schema"] == 1:
        return np.eye(4)
    probes = landmarks(asset.arrays["vertices"])
    predictions = [apply(frame, probes) - probes for frame in source_motions(request, asset, info)]
    if not predictions:
        return np.eye(4)
    motions = np.sort(predictions, axis=0)
    lower, upper = motions[(len(motions) - 1) // 2], motions[len(motions) // 2]
    displacement = np.clip(np.zeros_like(lower), lower, upper)
    if np.max(np.abs(displacement)) <= 64 * np.finfo(float).eps * max(1.0, np.abs(probes).max()):
        return np.eye(4)
    return rigid(probes, probes + displacement)


def apply(frame: Any, points: Any) -> Any:
    return points @ frame[:3, :3].T + frame[:3, 3]
