"""Compare interval rules on one fixed material base. All distances are in mm."""
import sys
from pathlib import Path

import numpy as np
from depth import Source
from part_exports import records
from preset_bank import Score, bank, best, continuous, observed_weights
from preset_study import describe
from quality import crossings, distances, samples, shell
from ray_inputs import load, placements, read_mesh
from shape_study import measure
from study import write_table


def lengths(row):
    hits = np.asarray(row, dtype=float)
    if len(hits) == 0 or len(hits) % 2 or not np.isfinite(hits).all() or np.any(np.diff(hits) < 0):
        raise ValueError('Expected finite ordered entry and exit pairs')
    return np.diff(hits)[::2]


def intervals(fit, rays):
    ids = np.flatnonzero(fit['measured'] & (fit['counts'] > 2))
    occupied, longest = fit['thickness'].copy(), fit['thickness'].copy()
    for i in ids:
        spans = lengths(rays[i])
        occupied[i], longest[i] = spans.sum(), spans.max()
    return dict(span=fit['thickness'], occupied=occupied, longest=longest)


def samples_for(fit, source):
    mesh = source.p, source.g
    current = measure(fit, mesh)
    hits = source.hits(fit['b'], fit['direction'])
    if not np.array_equal(current['counts'], [len(row) for row in hits]):
        raise ValueError('Inconsistent ray replay')
    return current, intervals(current, hits)


def policies(current, heights):
    for rule, h in heights.items():
        yield rule, dict(current, thickness=h)
    single = current['measured'] & (current['counts'] == 2)
    yield 'single', dict(current, measured=single)


def stability(before, after):
    raw, a = before
    filtered, b = after
    both = raw['measured'] & filtered['measured']
    for key in a:
        change = abs(a[key]-b[key])[both]
        yield dict(rule=key, common=int(both.sum()), over2=int(sum(change > 2)),
                   p95=round(np.percentile(change, 95), 5), worst=round(change.max(), 5))


class Evaluation:
    def __init__(self, source, fit):
        self.source = source
        self.points = samples(source.p, source.g, 20000, 95001)
        self.base, self.faces = fit['b'], fit['f']
        self.direction = fit['direction']
        self.cache = {}

    def validate(self, heights):
        key = heights.tobytes()
        if key not in self.cache:
            top = self.base + self.direction*heights[:, None]
            surface = shell(self.base, top, self.faces)
            toward = distances(self.points, surface)
            away = self.source.distance(samples(*surface, 20000, 95002))
            self.cache[key] = errors(toward, away, crossings(*surface))
        return self.cache[key]


def errors(toward, away, pairs):
    a, b = np.percentile(toward, [95, 99]), np.percentile(away, [95, 99])
    return dict(to_shell=round(a[0], 4), to_mesh=round(b[0], 4),
                p95=round(max(a[0], b[0]), 4), p99=round(max(a[1], b[1]), 4),
                crossings=pairs)


def fit_rule(trial, rule, evaluator, arrays):
    score = Score(trial)
    pool, issues, _ = bank(score, 32)
    preset = best(pool)
    refined = continuous(score, pool, issues)
    result = dict(rule=rule, observed=int(trial['measured'].sum()), **describe(preset))
    result.update(evaluator.validate(preset.height))
    result['refined'] = refined.mode
    result['refined_p95'] = evaluator.validate(refined.height)['p95']
    result['refined_crossings'] = evaluator.validate(refined.height)['crossings']
    result['issues'] = ' | '.join(sorted(issues))
    arrays[rule] = preset.height
    arrays[rule+'_refined'] = refined.height
    return result


def variants(fit, working, evaluator, arrays):
    yield fit_rule(fit, 'original', evaluator, arrays)
    if working is None:
        return
    current, h = working
    multi = current['measured'] & (current['counts'] > 2)
    fraction = observed_weights(current)[multi].sum()
    for rule, trial in policies(current, h):
        if not trial['measured'].any():
            continue
        row = fit_rule(trial, rule, evaluator, arrays)
        row.update(multiple=int(multi.sum()), multi_weight=round(fraction, 6))
        if rule != 'single':
            row['direct_p95'] = evaluator.validate(trial['thickness'])['p95']
        yield row


def evaluate(root, output, key, eligible):
    fit, target = load(root, output, key)
    name = key.split('-', 1)[1]
    source = Source(*target)
    arrays, delta, working = {}, [], None
    if name in eligible:
        proxy = Source(*read_mesh(output/(name+'.npz')))
        working = samples_for(fit, proxy)
        delta = list(stability(samples_for(fit, source), working))
    evaluator = Evaluation(source, fit)
    scores = list(variants(fit, working, evaluator, arrays))
    np.savez(output/(key+'-heights.npz'), **arrays)
    return scores, delta


def run(root):
    output = root/'ray-comparison'
    eligible = {r['source'] for r in records(output/'ray-sources.csv') if r['screen'] == 'True'}
    results, changes = [], []
    for key, group in placements(root, output):
        print(key, group, flush=True)
        scores, delta = evaluate(root, output, key, eligible)
        results.extend(dict(case=key, group=group, **r) for r in scores)
        changes.extend(dict(case=key, group=group, **r) for r in delta)
        write_table(output/'ray-scores.csv', results)
        write_table(output/'ray-stability.csv', changes)


if __name__ == '__main__':
    run(Path(sys.argv[1]))
