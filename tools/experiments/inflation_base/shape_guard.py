"""Intersection-aware decimation and an independent refit against its working surface."""
import sys
from pathlib import Path

import igl
import numpy as np
from anthroforge.application.mesh_fit import intake
from anthroforge.core.bone_resolution import face_target
from fitting import fit_base
from preset_geometry import PRIMARY
from preset_study import read_case
from shape_study import changes, measure, score_fields, screen, shape_metrics
from study import write_base, write_table

from anthroforge.native import bone_mesh
from anthroforge.native.mesh import GeometryEngine


def guarded(engine, target, percent, smooth):
    p, g = target
    raw = intake.triangles(engine, p/1000., g)
    source, info = bone_mesh.surface(raw, len(g), smooth)
    if not info.closed_manifold or info.pieces != 1:
        raise ValueError('Expected a single closed manifold')
    count = face_target(len(p), len(g), percent)
    v, f, _, _ = igl.qslim(source.array(0)*1000., source.array(3), count, True)
    if not len(f) or not np.isfinite(v).all():
        raise ValueError('QSlim produced no usable surface')
    report = bone_mesh.check(intake.triangles(engine, v/1000., f))
    return (v, f), report.closed_manifold


def reconstruct(folder, key, fit, target, working):
    newfit = fit_base(fit['a'], fit['f'], *working)
    path = folder/(key+'-fit.npz')
    write_base(path, fit['a'], fit['f'], newfit)
    with np.load(path) as refit:
        row = score_fields(dict(refit), target)
    shifts = np.linalg.norm(newfit.base-fit['b'], axis=1)
    row.update(base_shift_p95=round(np.percentile(shifts, 95), 4),
               missing=int(sum(~newfit.spans.valid)), gaps=int(sum(newfit.spans.gaps > 1)))
    return dict(case=key, **row)


def candidate(engine, target, percent, passes):
    working, closed = guarded(engine, target, percent, passes)
    row = dict(percent=percent, passes=passes, **shape_metrics(target, working, closed))
    row['screen'] = screen(row)
    return working, row


def choose(engine, target, attempts, key):
    for pct, passes in ((5, 12), (5, 0), (15, 12), (2, 12)):
        working, row = candidate(engine, target, pct, passes)
        print(key, pct, passes, row['self_pairs'], row['surface_p95'], row['screen'], flush=True)
        attempts.append(dict(case=key, **row))
        if row['screen']:
            return working, row
    return None, None


def evaluate(engine, root, folder, key, attempts):
    fit, target = read_case(root, key)
    working, metrics = choose(engine, target, attempts, key)
    if working is None:
        return dict(case=key, screen=False), dict(case=key, reason='No passing source')
    np.savez(folder/(key+'-filtered.npz'), p=working[0], g=working[1])
    current = measure(fit, working)
    fixed = dict(case=key, **metrics, **changes(fit, current), **score_fields(current, target))
    try:
        refit = reconstruct(folder, key, fit, target, working)
    except ValueError as error:
        refit = dict(case=key, reason=str(error))
    return fixed, refit


def run(root, output):
    output.mkdir(exist_ok=True, parents=True)
    engine = GeometryEngine()
    attempts, fixed, rebuilt = [], [], []
    for key in PRIMARY:
        same, refit = evaluate(engine, root, output, key, attempts)
        fixed.append(same)
        rebuilt.append(refit)
        write_table(output/'guard-attempts.csv', attempts)
        write_table(output/'guard-fixed.csv', fixed)
        write_table(output/'guard-rebuilt.csv', rebuilt)


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
