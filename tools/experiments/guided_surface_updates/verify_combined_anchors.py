"""Verify preserved frame families, one primary, and independent summed coordinates."""

import json

import compare_capture_policies as study
import numpy as np
import verify_capture_policies as verify
from compare_combined_anchors import FACE_OUTPUT, OUT


def family_masks(arrays):
    primary = arrays["weights"] == 1
    barycentrics = arrays["bindings"][:, 3:6]
    vertex = ~primary & (np.count_nonzero(barycentrics, axis=1) == 1)
    face = ~primary & np.all(barycentrics == 1 / 3, axis=1)
    assert np.all(primary.astype(int) + vertex + face == 1)
    return dict(primary=primary, vertex=vertex, face=face)


def compare_family(arrays, mask, original, selected, policies):
    for key in policies.FRAME_FIELDS:
        assert np.array_equal(arrays[key][mask], original[key][selected]), key
    return int(mask.sum())


def verify_capture(policies, primary, info):
    suffix = f"r{info['radius']}-p{info['power']}"
    arrays = dict(np.load(OUT / (info["label"] + ".npz")))
    originals = dict(primary=primary,
                     vertex=dict(np.load(study.OUT / f"global-{suffix}.npz")),
                     face=dict(np.load(FACE_OUTPUT / f"face-{suffix}.npz")))
    masks, counts = family_masks(arrays), {}
    for kind, original in originals.items():
        selected = np.ones(len(original["targets"]), bool) if kind == "primary" else None
        selected = original["weights"] != 1 if selected is None else selected
        counts[kind] = compare_family(arrays, masks[kind], original, selected, policies)
    return dict(policy=info["label"], frames=counts, total=len(arrays["targets"]))


def coordinates(output, bone, label, scale):
    path = output / "measurements" / f"{bone}-{label}-scale{scale}" / "latest.bin"
    return np.fromfile(path, dtype="<f8").reshape(-1, 3)


def sum_identity(row):
    bone = 25 if row["case"] == "Sternum" else 16
    suffix = row["policy"].removeprefix("combined-")
    vertex = coordinates(study.OUT, bone, "global-" + suffix, 1)
    face = coordinates(FACE_OUTPUT, bone, "face-" + suffix, 1)
    primary = coordinates(study.OUT, bone, "global-closest", 1)
    actual = coordinates(OUT, bone, row["policy"], 1)
    error = float(np.max(np.abs(actual - (vertex + face - primary))))
    assert error < 1e-10, error
    return dict(policy=row["policy"], case=row["case"], max_error=error)


def control_identity():
    for label in ("vertex-r0.09-p1", "face-r0.09-p1"):
        for bone in (16, 25):
            for scale in (0, .1, 1, 5, 10):
                old = coordinates(FACE_OUTPUT, bone, label, scale)
                current = coordinates(OUT, bone, label, scale)
                assert np.array_equal(current, old)
    return dict(identical_candidate_meshes=20)


def main():
    _, policies = study.environment(OUT)
    primary = dict(np.load(study.OUT / "global-closest.npz"))
    captures = json.loads((OUT / "captures.json").read_text())
    checked = [verify_capture(policies, primary, row)
               for row in captures if row["label"].startswith("combined-")]
    rows = json.loads((OUT / "grid.json").read_text())
    sums = [sum_identity(row) for row in rows if row["policy"].startswith("combined-")]
    result = dict(captures=checked, independent_sum_checks=sums,
                  controls=control_identity(), results=verify.verify_cases(OUT))
    study.save("verification.json", result, OUT)
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
