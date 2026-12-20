"""Reopen local captures and outputs, then verify geometry and replay independently."""
import csv
import sys
from pathlib import Path

import igl
import numpy as np
from chart import Chart, validate_footprint, verify_chart
from depth import Source
from fitting import fit_base
from quality import crossings, error, samples, shell
from replay import GAINS, Update


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def check_surfaces(a, f, out):
    require(np.array_equal(out["a"], a) and np.array_equal(out["f"], f), "Changed indices")
    ch = Chart(out["origin"], out["axis"], float(out["divergence"]))
    b, d, h = out["b"], out["direction"], out["thickness"]
    require(b.shape == a.shape == d.shape and h.shape == (len(a),), "Changed shape")
    require(np.allclose(np.linalg.norm(d, axis=1), 1.) and h.min() > 0., "Invalid extrusion")
    uv = ch.project(b)
    verify_chart(uv, f, validate_footprint(a, f))
    for amount in GAINS:
        top = b + (amount*h[:, None])*d
        require(np.allclose(ch.project(top), uv), "Projection changed during inflation")
        require(not crossings(top, f), "Sheet crossing")
        if amount:
            require(not crossings(*shell(b, top, f)), "Shell crossing")
    return b, b + h[:, None]*d


def check_replay(v, t, update):
    untouched = np.ones(len(v), dtype=bool)
    untouched[update.active] = False
    untouched[update.changed] = False
    for amount in GAINS:
        current = update.apply(v, amount)
        require(np.array_equal(current[untouched], v[untouched]), "Changed an unrelated vertex")
        require(not crossings(current, t), "Checkpoint crossing")
        require(igl.doublearea(current, t).min() > 1.e-10, "Collapsed checkpoint triangle")
    try:
        update.apply(v, 2.)
    except ValueError:
        return
    raise AssertionError("Unchecked replay allowed")


def facing_side(out, p, g):
    ch = Chart(out["origin"], out["axis"], float(out["divergence"]))
    points = samples(out["b"], out["f"], 8000, 92831)
    hits = Source(p, g).hits(points, ch.rays(points))
    spans = [r for r in hits if len(r) > 0 and len(r) % 2 == 0]
    require(len(spans) > 0, "No reference spans at new samples")
    near = np.array([abs(r[0]) for r in spans])
    far = np.array([abs(r[-1]) for r in spans])
    return [len(spans)/len(points), np.mean(near < far), *np.percentile(near, [50, 95])]


def resample(a, f, p, g, out):
    b, top = check_surfaces(a, f, out)
    target, fit = (p, g), shell(b, top, f)
    observations = [(target, fit), (fit, target), ((b, f), target)]
    p95 = [error(src, dst, 19400+i, 50000)[2] for i, (src, dst) in enumerate(observations)]
    return p95 + facing_side(out, p, g)


def check_case(path, data, row):
    name = row["case"]
    a, f, p, g = [data[k] for k in ("a", "f", "p", "g")]
    if row["state"] == "rejected":
        return rejection(a, f, p, g)
    with np.load(path/(name+".npz")) as out:
        metrics = resample(a, f, p, g, out)
    with np.load(path/(name+"-update.npz")) as replay:
        check_replay(data["v"], data["t"], Update(**dict(replay)))
    if row["state"] == "measured":
        require(max(metrics[:3]) <= 2., "Over 2 mm on independent sample")
    return metrics


def rejection(a, f, p, g):
    require(igl.facet_components(f)[0] > 1, "Unexpected single-patch failure")
    try:
        fit_base(a, f, p, g)
    except ValueError as exc:
        require("single disk" in str(exc), str(exc))
        return []
    raise AssertionError("Disconnected sheets accepted")


def run(root):
    folder = root/"measured"
    records = csv.DictReader((folder/"results.csv").read_text().splitlines())
    with (folder/"verification.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["case", "state", "target_p95", "shell_p95", "base_p95",
                         "span_fraction", "nearer_entry_fraction", "entry_median", "entry_p95"])
        for row in records:
            folder_name, stem = row["case"].split("-")
            with np.load(root/folder_name/(stem+".npz")) as data:
                values = check_case(folder, data, row)
            print(row["case"], row["state"], np.round(values, 3), flush=True)
            writer.writerow([row["case"], row["state"], *values])


if __name__ == "__main__":
    run(Path(sys.argv[1]))
