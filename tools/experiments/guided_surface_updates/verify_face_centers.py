"""Independent radius, centroid, weight and unchanged-control checks for face anchors."""

import importlib
import json

import compare_capture_policies as study
import numpy as np
import verify_capture_policies as verify
from compare_face_centers import OUT


def verify_weights(replay, policies, arrays, radius, power):
    extra = arrays["weights"] != 1
    ids = np.sort(arrays["point_ids"][~extra])
    assert np.array_equal(ids, np.arange(len(arrays["vertices"])))
    assert np.all(arrays["bindings"][extra, 3:6] == 1 / 3)
    points = policies.anchors(arrays, replay.SURFACES)
    distances = np.linalg.norm(points[extra] - arrays["references"][extra], axis=1)
    error = float(np.max(np.abs((1 - distances / radius) ** power - arrays["weights"][extra])))
    assert error < 1e-10 and np.all(distances < radius)
    return dict(additional_frames=int(extra.sum()), weight_error=error)


def verify_capture(replay, policies, primary, cloud, ids, info):
    arrays = dict(np.load(OUT / (info["label"] + ".npz")))
    radius = verify.verify_neighbor_counts(
        replay, policies, primary, cloud, arrays, info["radius"], ids
    )
    weights = verify_weights(replay, policies, arrays, info["radius"], info["power"])
    return dict(policy=info["label"], **radius, **weights)


def control_identity():
    for bone in (16, 25):
        for scale in (0, .1, 1, 5, 10):
            old = study.OUT / "measurements" / f"{bone}-global-r0.09-p1-scale{scale}"
            current = OUT / "measurements" / f"{bone}-vertex-r0.09-p1-scale{scale}"
            assert (old / "latest.bin").read_bytes() == (current / "latest.bin").read_bytes()
    return dict(byte_identical_candidate_meshes=10)


def support_details(replay, policies, primary, cloud):
    vertices = policies.vertex_cloud(replay.SURFACES)
    ids = np.unique(primary["triangles"][[2453]])
    rows = []
    for point in ids:
        centers = cloud["positions"][cloud["targets"] == 25]
        corners = vertices["positions"][vertices["targets"] == 25]
        face_distance = np.linalg.norm(centers - primary["vertices"][point], axis=1).min()
        vertex_distance = np.linalg.norm(corners - primary["vertices"][point], axis=1).min()
        rows.append(dict(point=int(point), nearest_sternum_face=float(face_distance),
                         nearest_sternum_vertex=float(vertex_distance)))
    return rows


def main():
    replay, policies = study.environment(OUT)
    faces = importlib.import_module("face_frames")
    primary = dict(np.load(OUT / "global-closest.npz"))
    cloud = faces.face_cloud(replay.SURFACES)
    ids = verify.selected_points(len(primary["vertices"]))
    captures = json.loads((OUT / "captures.json").read_text())
    checked = [verify_capture(replay, policies, primary, cloud, ids, row)
               for row in captures if row["label"].startswith("face-")]
    result = dict(captures=checked, controls=control_identity(),
                  results=verify.verify_cases(OUT),
                  sternum_triangle_2453=support_details(replay, policies, primary, cloud))
    study.save("verification.json", result, OUT)
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
