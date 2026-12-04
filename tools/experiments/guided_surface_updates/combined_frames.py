"""Combine the retained vertex and triangle-center policies with one primary frame."""

import numpy as np


def additional_batch(arrays, primary, policies):
    ids = arrays["point_ids"]
    matching = arrays["targets"] == primary["targets"][ids]
    matching &= np.all(arrays["bindings"] == primary["bindings"][ids], axis=1)
    assert np.array_equal(np.sort(ids[matching]), np.arange(len(primary["vertices"])))
    for key in policies.FRAME_FIELDS:
        assert np.array_equal(arrays[key][matching], primary[key][ids[matching]]), key
    return {key: arrays[key][~matching] for key in policies.FRAME_FIELDS}


def combine(primary, vertices, faces, policies):
    vertex_extra = additional_batch(vertices, primary, policies)
    face_extra = additional_batch(faces, primary, policies)
    batches = [policies.frame_batch(primary), vertex_extra, face_extra]
    arrays = primary | policies.combined(batches)
    details = dict(vertex_frames=len(vertex_extra["targets"]),
                   face_frames=len(face_extra["targets"]), primary_frames=len(primary["targets"]))
    return arrays, details
