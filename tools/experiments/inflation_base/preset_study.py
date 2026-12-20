"""Compare fixed construction presets with local least squares on six-batch captures."""
import csv
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
from preset_bank import LAWS, Candidate, Score, bank, best, continuous
from quality import crossings, error, shell
from study import write_table


def read_case(root, key):
    folder, code = key.split('-')
    archive = 'control_results' if folder == 'saved' else 'measured'
    with np.load(root/archive/(key+'.npz')) as record:
        fit = dict(record)
    with np.load(root/folder/(code+'.npz')) as data:
        if any(not np.array_equal(data[k], fit[k]) for k in ('a', 'f')):
            raise ValueError("Footprint changed since base reconstruction")
        return fit, (data['p'], data['g'])


def select(score, pool, fit):
    winners = {'direct': Candidate('SAMPLES', -2, None, fit['thickness'], 0., np.zeros(1))}
    for count in (0, 8, 32, 128):
        winners[str(count)] = best(row for row in pool if row.index <= count)
    candidates = [row for row in pool if row.index <= 32]
    winners['discrete'] = best(score.evaluate(r.mode, r.index, r.x, True) for r in candidates)
    return winners


def search(fit):
    score = Score(fit)
    small, warnings, bank_ms = bank(score, 32)
    start = perf_counter()
    refined = continuous(score, small, warnings)
    extra_ms = (perf_counter()-start)*1000
    pool, issues, _ = bank(score, 128)
    winners = select(score, pool, fit)
    winners['refined'] = refined
    audit = dict(bank_ms=round(bank_ms, 3), extra_ms=round(extra_ms, 3),
                 eligible=len(small), issues=' | '.join(sorted(warnings | issues)))
    return winners, audit, small


def geometry(target, fit, heights):
    b, d, f = fit['b'], fit['direction'], fit['f']
    surface = shell(b, b+d*heights[:, None], f)
    to_shell = error(target, surface, 95001, 20000)[2]
    to_mesh = error(surface, target, 95002, 20000)[2]
    return dict(mesh_to_shell=round(to_shell, 4), shell_to_mesh=round(to_mesh, 4),
                p95=round(max(to_shell, to_mesh), 4), crossings=crossings(*surface))


def describe(candidate):
    return dict(model=candidate.mode, index=candidate.index,
                depth_mm=round(candidate.depth, 6), rmse=round(candidate.rmse, 5))


def measure(root, row):
    fit, target = read_case(root, row['case'])
    winners, audit, small = search(fit)
    common = dict(case=row['case'], state=row['state'])
    for mode in LAWS:
        options = [r for r in small if r.mode == mode]
        audit[mode] = round(best(options).rmse, 5) if options else ''
    metrics = []
    for method, result in winners.items():
        quality = geometry(target, fit, result.height)
        metrics.append(dict(**common, method=method, **describe(result), **quality))
    return metrics, dict(**common, **audit)


def run(root, output):
    output.mkdir(exist_ok=True, parents=True)
    with (root/'checkpoints.csv').open(encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    metrics, audit = [], []
    for row in rows:
        if row['state'] not in ('measured', 'review'):
            continue
        cases, stats = measure(root, row)
        print(row['case'], [r['p95'] for r in cases], flush=True)
        metrics.extend(cases)
        audit.append(stats)
    write_table(output/'preset-results.csv', metrics)
    write_table(output/'preset-audit.csv', audit)


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
