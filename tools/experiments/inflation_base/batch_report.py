"""Verify paired captures and report failed footprint selection separately from fitting."""
import csv
import sys
from pathlib import Path

import igl
import numpy as np
from fitting import fit_base
from six_batch import CODES, SAVED, stages
from study import write_table
from verify import check_case, require


def rows(path):
    return list(csv.DictReader(path.read_text().splitlines()))


def load(root, key):
    folder, name = key.split("-")
    return np.load(root/folder/(name+".npz"))


def check_fixed(root, observations):
    checkpoints, references = {}, {}
    for row in observations:
        guide, code = row["case"].split("-")
        if not row["vertices"]:
            continue
        with load(root, row["case"]) as data:
            compare(references, code, data, ("p", "g"))
            compare(checkpoints, guide, data, ("v", "t", "checkpoint"))
    require(len(checkpoints) == 6 and len(references) == len(CODES), "Missing comparison")
    return {str(arrays[-1]): guide for guide, arrays in checkpoints.items()}


def compare(store, key, data, fields):
    if key not in store:
        store[key] = [data[k] for k in fields]
    for k, original in zip(fields, store[key], strict=True):
        require(np.array_equal(original, data[k]), f"Unpaired {key} {k}")


def add_controls(root, observations, stages_by_id):
    for code in SAVED:
        key = f"saved-FMA{code}"
        with load(root, key) as control:
            stage = stages_by_id[str(control["checkpoint"])]
            original = f"{stage}-FMA{code}"
            with load(root, original) as data:
                for field in ("p", "g", "v", "t"):
                    require(np.array_equal(data[field], control[field]), "Changed control input")
        source = next(r for r in observations if r["case"] == original)
        yield dict(source, case=key, proposed="", selected="", invalid="", guide=stage)


def reject(data, reason):
    try:
        fit_base(*[data[k] for k in ("a", "f", "p", "g")])
    except ValueError as exc:
        require(str(exc) == reason, "Rejection reason changed")
        return
    raise AssertionError("Previously rejected geometry now accepted")


def verify_fit(folder, data, item):
    if item["state"] == "rejected":
        reject(data, item["reason"])
        return dict(state="rejected", reason=item["reason"])
    independent = check_case(folder, data, item)
    shell = max(float(item[k]) for k in ("p95_target", "p95_shell"))
    return dict(state=item["state"], shell_p95=round(shell, 3),
                base_p95=round(float(item["p95_base"]), 3),
                fresh_shell_p95=round(max(independent[:2]), 3),
                fresh_base_p95=round(independent[2], 3))


def report(root, row, metrics):
    key = row["case"]
    row.setdefault("guide", key.split("-")[0])
    if not row["vertices"]:
        require(key not in metrics and row["error"], "Missing capture without error")
        return dict(row, state="no footprint")
    folder, item = metrics[key]
    with load(root, key) as data:
        f = data["f"]
        regions = igl.facet_components(f)[0]
        holes = len(igl.boundary_loop_all(f))-regions
        row.update(vertices=len(data["a"]), regions=regions, holes=holes)
        require(regions == int(item["regions"]), "Component mismatch")
        row.update(verify_fit(folder, data, item))
    return row


def run(root):
    obs = rows(root/"observations.csv")
    expected = {f"g{i}-FMA{c}" for c in CODES for i in stages(c)}
    require({r["case"] for r in obs} == expected and len(obs) == len(expected), "Missing tests")
    ordered = check_fixed(root, obs)
    obs += list(add_controls(root, obs, ordered))
    folders = (root/"measured", root/"control_results")
    metrics = {r["case"]: (f, r) for f in folders for r in rows(f/"results.csv")}
    require(set(metrics) == {r["case"] for r in obs if r["vertices"]}, "Unexpected fit set")
    write_table(root/"checkpoints.csv", [report(root, r, metrics) for r in obs])


if __name__ == "__main__":
    run(Path(sys.argv[1]))
