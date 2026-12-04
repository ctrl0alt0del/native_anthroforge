"""Compare nearby triangle centers with the retained all-bone vertex-frame experiment."""

import importlib
import json
import sys

import compare_capture_policies as study
import numpy as np

OUT = study.BASE / "face-center-policies"


def capture_controls(replay, policies):
    primary = dict(np.load(study.OUT / "global-closest.npz"))
    old = dict(np.load(study.OUT / "global-r0.09-p1.npz"))
    cloud = policies.vertex_cloud(replay.SURFACES)
    current, details = policies.global_nearby(
        replay.causal.ENGINE, replay.SURFACES, primary, cloud, .09
    )
    assert all(np.array_equal(current[key], old[key]) for key in old)
    controls = [study.retain("vertex-r0.09-p1", current, policies, OUT, **details),
                study.retain("global-closest", primary, policies, OUT)]
    return primary, controls


def capture_centers(replay, policies):
    faces = importlib.import_module("face_frames")
    primary, captures = capture_controls(replay, policies)
    cloud = faces.face_cloud(replay.SURFACES)
    for radius in (.045, .09, .18, .36):
        for power in (1, 2):
            arrays, info = policies.global_nearby(
                replay.causal.ENGINE, replay.SURFACES, primary, cloud, radius, power,
                make_batch=faces.face_batch,
            )
            label = f"face-r{radius}-p{power}"
            captures.append(study.retain(label, arrays, policies, OUT,
                                        face_centers=len(cloud["targets"]), **info))
    study.save("captures.json", captures, OUT)


def main():
    replay, policies = study.environment(OUT)
    action = sys.argv[1] if len(sys.argv) > 1 else "capture"
    if action == "capture":
        capture_centers(replay, policies)
    elif action == "grid":
        labels = [r["label"] for r in json.loads((OUT / "captures.json").read_text())]
        study.sweep(replay, labels, (1,), "grid.json", OUT)
    elif action == "confirm":
        study.sweep(replay, sys.argv[2:], (0, .1, 5, 10), "confirmation.json", OUT)
    else:
        raise ValueError("Use capture, grid, or confirm POLICY...")


if __name__ == "__main__":
    main()
