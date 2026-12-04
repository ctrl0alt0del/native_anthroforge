"""Replay one closest frame plus both nearby bone vertices and triangle centers."""

import json
import sys

import compare_capture_policies as study
import numpy as np
from combined_frames import combine
from compare_face_centers import OUT as FACE_OUTPUT

OUT = study.BASE / "combined-anchor-policies"


def capture_controls(policies):
    paths = (("vertex-r0.09-p1", study.OUT / "global-r0.09-p1.npz"),
             ("face-r0.09-p1", FACE_OUTPUT / "face-r0.09-p1.npz"))
    return [study.retain(label, dict(np.load(path)), policies, OUT) for label, path in paths]


def capture_combined(policies):
    primary = dict(np.load(study.OUT / "global-closest.npz"))
    captures = capture_controls(policies)
    for radius in (.045, .09, .18, .36):
        for power in (1, 2):
            vertices = dict(np.load(study.OUT / f"global-r{radius}-p{power}.npz"))
            faces = dict(np.load(FACE_OUTPUT / f"face-r{radius}-p{power}.npz"))
            arrays, info = combine(primary, vertices, faces, policies)
            label = f"combined-r{radius}-p{power}"
            captures.append(study.retain(label, arrays, policies, OUT,
                                        radius=radius, power=power, gain=1, **info))
    study.save("captures.json", captures, OUT)


def main():
    replay, policies = study.environment(OUT)
    action = sys.argv[1] if len(sys.argv) > 1 else "capture"
    if action == "capture":
        capture_combined(policies)
    elif action == "grid":
        labels = [r["label"] for r in json.loads((OUT / "captures.json").read_text())]
        study.sweep(replay, labels, (1,), "grid.json", OUT)
    elif action == "confirm":
        study.sweep(replay, sys.argv[2:], (0, .1, 5, 10), "confirmation.json", OUT)
    else:
        raise ValueError("Use capture, grid, or confirm POLICY...")


if __name__ == "__main__":
    main()
