"""Hold the six-batch base fixed and measure the effect of source simplification."""
import sys
from pathlib import Path

import igl
import numpy as np
from anthroforge.application.mesh_fit import intake
from anthroforge.core.bone_resolution import face_target
from depth import Source, seed
from preset_bank import Score, bank, best, continuous
from preset_geometry import PRIMARY
from preset_study import geometry, read_case
from quality import compare, crossings, volume
from study import write_table

from anthroforge.native import bone_mesh
from anthroforge.native.mesh import GeometryEngine

LEVELS = ((100, 0), (15, 0), (5, 0), (2, 0), (15, 12), (5, 12), (2, 12))


def simplify(mesh, percent, passes):
    count = face_target(mesh.counts[0], mesh.counts[3], percent)
    reduced, report = bone_mesh.surface(mesh, count, passes, relative=True)
    return (reduced.array(0).copy()*1000, reduced.array(3).copy()), report.closed_manifold


def topology(points, faces):
    return (igl.facet_components(faces)[0], len(points)-len(igl.edges(faces))+len(faces))


def shape_metrics(original, working, closed):
    dist = compare(original, working, 20000).max(axis=0)
    drift = volume(*working)/volume(*original)-1
    return dict(faces=len(working[1]), closed=closed, same_topology_counts=(
        topology(*original) == topology(*working)), self_pairs=crossings(*working),
        volume_change_pct=round(100*drift, 4), surface_p95=round(dist[2], 4),
        surface_p99=round(dist[3], 4), sample_max=round(dist[4], 4))


def measure(fit, working):
    spans = seed(Source(*working), fit['b'], fit['f'], fit['direction'])
    return dict(fit, thickness=spans.high-spans.low, measured=spans.valid,
                counts=spans.count, gaps=spans.gaps)


def local_contrast(fit, common):
    links = igl.adjacency_matrix(fit['f']).tocsr().astype(float)
    count = links @ common.astype(float)
    use = common & (count >= 3)
    h = fit['thickness']
    difference = h[use]-(links @ (h*common))[use]/count[use]
    return round(np.sqrt(np.mean(difference**2)), 5)


def changes(before, after):
    mask, valid = before['measured'], after['measured']
    common = mask & valid
    delta = abs(after['thickness']-before['thickness'])[common]
    return dict(lost=int(sum(mask & ~valid)), gained=int(sum(valid & ~mask)),
                thickness_p95=round(np.percentile(delta, 95), 4), max_change=round(delta.max(), 4),
                contrast_before=local_contrast(before, common),
                contrast_after=local_contrast(after, common))


def score_fields(fit, original):
    score = Score(fit)
    pool, issues, _ = bank(score, 32)
    preset = best(pool)
    refined = continuous(score, pool, issues)
    row = dict(preset=preset.mode, index=preset.index, refined=refined.mode,
               issues=' | '.join(sorted(issues)))
    for label, candidate in [('bank', preset), ('solve', refined)]:
        row[label+'_rmse'] = round(candidate.rmse, 5)
        row[label+'_depth'] = round(candidate.depth, 5)
        row.update(validation(original, fit, candidate.height, label))
    row.update(validation(original, fit, fit['thickness'], 'direct'))
    return row


def validation(original, fit, heights, label):
    metrics = geometry(original, fit, heights)
    return {label+'_'+field: metrics[field] for field in ('p95', 'crossings')}


def screen(row):
    return (row['closed'] and row['same_topology_counts'] and row['self_pairs'] == 0
            and row['surface_p95'] <= .5 and row['surface_p99'] <= 1.
            and abs(row['volume_change_pct']) <= 2.)


def trial(fit, original, mesh, percent, passes):
    if percent == 100:
        working, closed = original, bone_mesh.check(mesh).closed_manifold
    else:
        working, closed = simplify(mesh, percent, passes)
    row = shape_metrics(original, working, closed)
    current = measure(fit, working)
    row.update(changes(fit, current))
    if percent == 100:
        if row['lost'] or row['gained'] or row['max_change'] > .001:
            raise ValueError('Raw ray replay changed. Check input arrays.')
        current = fit
    row.update(screen=screen(row), **score_fields(current, original))
    return row


def run(root, output):
    output.mkdir(exist_ok=True, parents=True)
    engine = GeometryEngine()
    rows = []
    for key in PRIMARY:
        fit, original = read_case(root, key)
        mesh = intake.triangles(engine, original[0]/1000., original[1])
        for pct, smooth in LEVELS:
            row = dict(case=key, percent=pct, passes=smooth)
            row.update(trial(fit, original, mesh, pct, smooth))
            print(key, pct, smooth, row['surface_p95'], row['bank_p95'], flush=True)
            rows.append(row)
        write_table(output/'shape-levels.csv', rows)


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
