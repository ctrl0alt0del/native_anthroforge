"""Check experimental capture against exhaustive surface and vertex-distance queries."""

import json

import numpy as np
from compare_capture_policies import OUT, environment, save


def selected_points(count):
    sample = np.linspace(0, count - 1, 128).astype(int)
    return np.unique(np.r_[sample, [787, 933, 10487]])


def exhaustive_distances(replay, policies, points):
    from anthroforge.native import point_attachments

    count = len(points)
    points = np.tile(points, (len(replay.SURFACES), 1))
    forced = np.repeat(np.arange(len(replay.SURFACES)), count)
    handles, frames = [s.mesh.handle for s in replay.SURFACES], [s.frame for s in replay.SURFACES]
    targets, records = point_attachments.capture(
        replay.causal.ENGINE, handles, frames, points, forced
    )
    query = dict(targets=targets, bindings=records)
    distances = np.linalg.norm(policies.anchors(query, replay.SURFACES) - points, axis=1)
    return distances.reshape(len(replay.SURFACES), count).min(axis=0)


def verify_closest(replay, policies, arrays, ids):
    points = arrays["vertices"][ids]
    expected = exhaustive_distances(replay, policies, points)
    actual = np.linalg.norm(policies.anchors(arrays, replay.SURFACES)[ids] - points, axis=1)
    error = float(np.max(np.abs(expected - actual)))
    assert error < 1e-10, error
    return dict(points=len(ids), exhaustive_surface_queries=len(ids) * len(replay.SURFACES),
                max_distance_error=error)


def verify_radius(replay, policies, primary, cloud, ids, radius, power):
    arrays = dict(np.load(OUT / f"global-r{radius}-p{power}.npz"))
    result = verify_neighbor_counts(replay, policies, primary, cloud, arrays, radius, ids)
    return result | dict(power=power)


def verify_neighbor_counts(replay, policies, primary, cloud, arrays, radius, ids):
    counts = np.bincount(arrays["point_ids"], minlength=len(primary["vertices"])) - 1
    anchors = policies.anchors(primary, replay.SURFACES)
    for point in ids:
        distances = np.linalg.norm(cloud["positions"] - primary["vertices"][point], axis=1)
        same_bone = cloud["targets"] == primary["targets"][point]
        same_anchor = np.linalg.norm(cloud["positions"] - anchors[point], axis=1) <= 1e-10
        expected = np.count_nonzero((distances < radius) & ~(same_bone & same_anchor))
        assert counts[point] == expected, (point, counts[point], expected)
    return dict(points=len(ids), radius=radius, sample_cloud_size=len(cloud["targets"]))


def verify_global_weights(replay, policies, radius, power):
    arrays = dict(np.load(OUT / f"global-r{radius}-p{power}.npz"))
    extra = arrays["weights"] != 1
    primary_ids = arrays["point_ids"][~extra]
    assert np.array_equal(np.sort(primary_ids), np.arange(len(arrays["vertices"])))
    records = arrays["bindings"][extra, 3:6]
    assert np.all(np.count_nonzero(records, axis=1) == 1) and np.all(records.max(axis=1) == 1)
    offsets = policies.anchors(arrays, replay.SURFACES) - arrays["references"]
    distances = np.linalg.norm(offsets, axis=1)
    expected = np.maximum(0, 1 - distances[extra] / radius) ** power
    error = float(np.max(np.abs(expected - arrays["weights"][extra]), initial=0))
    assert error < 1e-10 and np.all(distances[extra] < radius)
    return dict(frames=len(records), weight_error=error, radius=radius, power=power)


def primary_details(replay, policies, point):
    arrays = replay.ARRAYS
    rows = np.flatnonzero(arrays["point_ids"] == point)
    distances = np.linalg.norm(policies.anchors(arrays, replay.SURFACES)[rows]
                               - arrays["vertices"][point], axis=1)
    return [dict(bone=int(arrays["targets"][r]), distance=float(d),
                 weights={str(p): float((distances.min() / d) ** p) for p in (1, 2, 4)})
            for r, d in zip(rows, distances, strict=True)]


def witness_details(replay, policies, primary, cloud):
    details = []
    for point, moving_bone in ((787, 25), (933, 25), (10487, 17)):
        vertices = cloud["positions"][cloud["targets"] == moving_bone]
        nearest = np.linalg.norm(vertices - primary["vertices"][point], axis=1).min()
        details.append(dict(point=point, original_bone=int(replay.BIND["bones"][point]),
                            global_bone=int(primary["targets"][point]), moving_bone=moving_bone,
                            nearest_moving_bone_vertex=float(nearest),
                            primary_frames=primary_details(replay, policies, point)))
    return details


def verify_cases(output=OUT):
    rows = json.loads((output / "grid.json").read_text())
    rows += json.loads((output / "confirmation.json").read_text())
    assert all(row["parity"] < 1e-10 and row["reversal_error"] < 1e-10 for row in rows)
    identical = all(r["audit"]["whole_shell"]["bones"] == r["audit"]["whole_shell"]["obstacles"]
                    for r in rows)
    return dict(cases=len(rows), parity_max=max(r["parity"] for r in rows),
                reversal_max=max(r["reversal_error"] for r in rows), identical_audits=identical)


def main():
    replay, policies = environment()
    primary = dict(np.load(OUT / "global-closest.npz"))
    cloud = policies.vertex_cloud(replay.SURFACES)
    ids = selected_points(len(primary["vertices"]))
    radius = [verify_radius(replay, policies, primary, cloud, ids, r, p)
              for r in (.045, .09, .18, .36) for p in (1, 2)]
    weights = [verify_global_weights(replay, policies, r, p)
               for r in (.045, .09, .18, .36) for p in (1, 2)]
    result = dict(closest=verify_closest(replay, policies, primary, ids), radius=radius,
                  weights=weights, witnesses=witness_details(replay, policies, primary, cloud),
                  results=verify_cases())
    save("verification.json", result)
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
