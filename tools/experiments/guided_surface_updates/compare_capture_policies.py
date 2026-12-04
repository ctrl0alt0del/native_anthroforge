"""Replay the retained 0.4.6 Sternum/Toe fixtures through separate capture policies."""

import importlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "build/qualification-046/crossing-visualization"
OUT = BASE / "weighted-capture-policies"


def environment(output=OUT):
    sys.path.insert(0, str(BASE))
    replay = importlib.import_module("run_multiple")
    policies = importlib.import_module("capture_policies")
    output.mkdir(exist_ok=True)
    replay.causal.OUT = output / "measurements"
    replay.causal.OUT.mkdir(exist_ok=True)
    return replay, policies


def save(name, value, output=OUT):
    (output / name).write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")


def retain(label, arrays, policies, output=OUT, **details):
    np.savez_compressed(output / (label + ".npz"), **arrays)
    info = dict(label=label, **policies.statistics(arrays), **details)
    save(label + ".json", info, output)
    print("capture", json.dumps(info), flush=True)
    return info


def capture_weighted(replay, policies):
    captures = []
    for power in (1, 2, 4):
        arrays = policies.relative_weights(replay.ARRAYS, replay.SURFACES, power)
        label = f"weighted-p{power}"
        captures.append(retain(label, arrays, policies, power=power))
        nearby, details = replay.with_nearby(.5, 1, 1, arrays)
        captures.append(retain(label + "-nearby", nearby, policies, power=power, nearby=details))
    return captures


def capture_global(replay, policies):
    arrays = policies.global_closest(replay.causal.ENGINE, replay.SURFACES, replay.ARRAYS)
    changed = int(np.count_nonzero(arrays["targets"] != replay.BIND["bones"]))
    captures = [retain("global-closest", arrays, policies, changed_primary_bones=changed)]
    cloud = policies.vertex_cloud(replay.SURFACES)
    for radius in (.045, .09, .18, .36):
        for power in (1, 2):
            nearby, details = policies.global_nearby(
                replay.causal.ENGINE, replay.SURFACES, arrays, cloud, radius, power
            )
            label = f"global-r{radius}-p{power}"
            captures.append(retain(label, nearby, policies, **details))
    return captures


def capture_all(replay, policies):
    controls = [retain("original-single", replay.single(), policies),
                retain("unweighted-multiple", replay.ARRAYS, policies)]
    captures = controls + capture_weighted(replay, policies) + capture_global(replay, policies)
    save("captures.json", captures)


def all_bone_defects(replay, folder):
    outside = replay.causal.read_rows(folder / "outside.csv")
    pairs = replay.causal.read_rows(folder / "pairs.csv")
    affected = {int(r["bone"]) for r in pairs}
    affected.update(int(r["bone"]) for r in outside if int(r["side"]) == -1)
    return {str(bone): replay.causal.summary(folder, bone) for bone in sorted(affected)}


def evaluate_case(replay, label, name, bone, delta, output=OUT):
    arrays = dict(np.load(output / (label + ".npz")))
    data = dict(bone=bone, folder=BASE / f"scale-sweep/{name}-{delta}")
    tag = f"{label}-scale{delta}"
    result = replay.measure(data, arrays, tag)
    folder = replay.causal.OUT / f"{bone}-{tag}"
    result["all_bones"] = all_bone_defects(replay, folder)
    result.update(policy=label, case=name, delta=delta)
    return result


def sweep(replay, labels, deltas, filename, output=OUT):
    results = []
    for label in labels:
        for name, bone in (("Sternum", 25), ("Little_Toe", 16)):
            for delta in deltas:
                result = evaluate_case(replay, label, name, bone, delta, output)
                results.append(result)
                save(filename, results, output)
    return results


def main():
    replay, policies = environment()
    action = sys.argv[1] if len(sys.argv) > 1 else "capture"
    if action == "capture":
        capture_all(replay, policies)
    elif action == "grid":
        labels = [row["label"] for row in json.loads((OUT / "captures.json").read_text())]
        sweep(replay, labels, (1,), "grid.json")
    elif action == "confirm":
        sweep(replay, sys.argv[2:], (0, .1, 5, 10), "confirmation.json")
    else:
        raise ValueError("Use capture, grid, or confirm POLICY...")


if __name__ == "__main__":
    main()
