"""Run against real footprint previews, preserving failures and diagnostics."""
import csv
import sys
from pathlib import Path
from time import perf_counter

import igl
import numpy as np
from chart import norm, verify_chart
from fitting import fit_base
from quality import compare, crossings, error, shell, volume
from replay import GAINS, bake


def baseline(a, f, fit):
    # Ablate only the base. Even this control receives the fitted outer positions.
    return shell(a, fit.inflate(1.), f)


def metrics(a, f, p, g, fit):
    dst = fit.surface(f)
    reference_volume = volume(p, g)
    if abs(reference_volume) < 1.e-10:
        raise ValueError("Reference has zero signed volume")
    err = compare((p, g), dst, 40000)
    fixed = compare((p, g), baseline(a, f, fit), 40000)
    deep = error((fit.base, f), (p, g), 873, 20000)
    return dict(p95_base=deep[2], p95_target=err[0, 2], p95_shell=err[1, 2],
                worst_sample=err[:, 4].max(),
                p99=err[:, 3].max(), attached_p95=fixed[:, 2].max(),
                signed_volume_ratio=volume(*dst)/reference_volume, target_crossings=crossings(p, g))


def integrity(fit, f):
    v, g = fit.surface(f)
    if not igl.is_edge_manifold(g)[0] or not igl.is_vertex_manifold(g).all():
        raise ValueError("Invalid shell connectivity")
    if len(igl.boundary_facets(g)[0]) or igl.doublearea(v, g).min() < 1.e-10 or crossings(v, g):
        raise ValueError("Invalid shell geometry")
    for gain in GAINS:
        w = fit.inflate(gain)
        verify_chart(fit.chart.project(w), f, igl.boundary_loop(f))
        if crossings(w, f):
            raise ValueError("Surface intersection during inflation")
    return dict(sheet_crossings=0, shell_crossings=0)


def time_update(v, update):
    times = []
    for gain in GAINS * 50:
        start = perf_counter()
        update.apply(v, gain)
        times.append((perf_counter() - start)*1000.)
    return np.median(times), np.percentile(times, 95)


def benchmark(a, v, t, fit, path):
    start = perf_counter()
    update = bake(a, v, t, fit)
    secs = perf_counter() - start
    median, tail = time_update(v, update)
    np.savez(path, **vars(update))
    return dict(guide_vertices=len(v), mapped=len(update.active), transition=len(update.changed),
                lateral_fraction=update.lateral, clamped=int((update.start < update.floor).sum()),
                checkpoint_crossings=0, bake_seconds=secs, replay_ms=median, replay_p95_ms=tail)


def write_base(path, a, f, fit):
    s = fit.spans
    np.savez(path, a=a, f=f, b=fit.base, direction=fit.direction, thickness=fit.thickness,
             measured=s.valid, gaps=s.gaps, counts=s.count, axis=fit.chart.axis,
             origin=fit.chart.origin, divergence=fit.chart.divergence)
    with np.load(path) as saved:
        if not np.array_equal(saved["f"], f) or not np.array_equal(saved["a"], a):
            raise ValueError("Footprint indices changed on disk")
        c = saved["b"] + saved["thickness"][:, None] * saved["direction"]
        if not np.array_equal(c, fit.inflate(1.)):
            raise ValueError("Inflation changed during round trip")


def details(a, fit):
    s = fit.spans
    return dict(hit_percent=100*s.valid.mean(), odd=int((s.count % 2).sum()),
                layered_mm1=int((s.gaps > 1).sum()), max_gap=s.gaps.max(),
                base_median=np.median(norm(fit.base - a)),
                warp_max=norm(fit.origin-a).max())


def trial(row, source, output):
    a, f, p, g, v, t = [source[k] for k in ("a", "f", "p", "g", "v", "t")]
    components = igl.facet_components(f)[0]
    row.update(vertices=len(a), faces=len(f), regions=components, target_faces=len(g))
    start = perf_counter()
    fit = fit_base(a, f, p, g)
    row.update(fit_seconds=perf_counter()-start)
    row.update(integrity(fit, f))
    row.update(details(a, fit))
    row.update(metrics(a, f, p, g, fit))
    write_base(output/(row["case"]+".npz"), a, f, fit)
    row.update(benchmark(a, v, t, fit, output/(row["case"]+"-update.npz")))
    row["state"] = assess(row)


def assess(row):
    worst = max(row["p95_target"], row["p95_shell"], row["p95_base"])
    return "review" if worst > 2. or row["layered_mm1"] > row["vertices"]*.05 else "measured"


def run(inputs, output):
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in inputs:
        row = dict(case=path.parent.name + "-" + path.stem)
        with np.load(path) as source:
            try:
                trial(row, source, output)
            except ValueError as exc:
                row.update(state="rejected", reason=str(exc))
        print(row["case"], row["state"], row.get("reason", ""), row.get("p95_target"), flush=True)
        rows.append(row)
        write_table(output / "results.csv", rows)


def write_table(path, rows):
    keys = dict.fromkeys(k for r in rows for k in r)
    with path.open("w", newline="", encoding="utf-8") as stream:
        table = csv.DictWriter(stream, fieldnames=keys)
        table.writeheader()
        table.writerows(rows)


if __name__ == "__main__":
    files = [path for name in sys.argv[2:] for path in sorted(Path(name).glob("*.npz"))]
    run(files, Path(sys.argv[1]))
