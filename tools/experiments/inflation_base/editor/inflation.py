"""Construction selects a neutral field. Customization consumes its frozen arrays."""
from dataclasses import asdict
from time import perf_counter

import numpy as np
from base_study import Creases
from depth import Source, seed
from falloff import Profiles, fade
from preset_bank import FLOOR_MM, Score, Sheet, bank, best, settings
from preset_study import describe
from quality import shell, volume
from ray_compare import Evaluation
from shape_guard import choose

from .geometry import checked_surface
from .placement import number


def measurements(engine, state, reduced):
    fit, reference = state['fit'], state['reference']
    target, stats = reference, None
    if reduced:
        target, stats = choose(engine, reference, [], 'candidate')
        if target is None:
            raise ValueError('No reduction passed. Choose full resolution to score the original.')
    spans = seed(Source(*target), fit['b'], fit['f'], fit['direction'])
    if not spans.valid.any():
        raise ValueError('All rays missed. Revise placement or the footprint.')
    return spans, stats


def shortlist(pool):
    winners = [best(r for r in pool if r.mode == m) for m in sorted({r.mode for r in pool})]
    rows = winners + sorted(pool, key=lambda r: r.rmse)[:5]
    return {f'{r.mode}-{r.index}': r for r in rows}


def candidate(evaluation, fit, row, reference_volume):
    surface = fit['b'] + fit['direction']*row.height[:, None]
    change = volume(*shell(fit['b'], surface, fit['f']))/reference_volume - 1
    return dict(**describe(row), **evaluation.validate(row.height),
                **Creases(fit['f']).measure(surface), volume=round(100*change, 2))


def rank(fit, pool, target):
    evaluation = Evaluation(Source(*target), fit)
    reference_volume = volume(*target)
    if abs(reference_volume) <= 1e-9:
        raise ValueError('No signed reference volume. Review source closure and orientation.')
    options = {key: candidate(evaluation, fit, row, reference_volume) for key, row in pool.items()}
    eligible = [k for k, r in options.items() if not r['crossings']]
    if not eligible:
        raise ValueError('All shortlisted shells intersect. Revise the base.')
    winner = min(eligible, key=lambda k: (options[k]['p95'], options[k]['bend']))
    return options, winner


def search(engine, state, p):
    spans, stats = measurements(engine, state, p['reduce'])
    fit = state['fit']
    model = dict(fit, thickness=spans.high, measured=spans.valid)
    pool, warnings, elapsed = bank(Score(model), 32)
    if not pool:
        raise ValueError('No compatible model. '+ ' '.join(sorted(warnings)))
    subset = shortlist(pool)
    options, winner = rank(fit, subset, state['reference'])
    report = dict(count=len(pool), warnings=sorted(warnings), ms=round(elapsed),
                  options=options, reduced=stats, winner=winner)
    report['changed'] = int(sum(spans.count != state['spans'].count))
    return dict(state, bank=report, pool=subset, observed=spans)


def filtered(fit, height, p):
    profiles = Profiles(fit, height)
    raised = (number(p['rim'], .1, 5)-FLOOR_MM)*(1-fade(profiles.x/.3))
    strength = number(p['fair'], 0, 2)
    raw = height+raised
    return profiles.fair(raw, .5, strength) if strength else raw


def detail(state, h, mix, distance):
    spans, full = state['observed'], state['spans']
    reliable = spans.valid & full.valid & (full.count == 2) & (spans.count == 2)
    reliable &= (spans.high > FLOOR_MM) & (full.high > FLOOR_MM)
    change = np.where(reliable, spans.high-h, 0.)
    return h + mix*change*fade(distance/.15)


def neutral(state, p):
    row = state['pool'][p['preset']]
    fit = state['fit']
    sheet = Sheet(fit)
    h = filtered(fit, row.height, p)
    mix = number(p['detail'], 0, 1)
    h = detail(state, h, mix, sheet.distance/sheet.radius)
    params = asdict(settings(row.mode, row.x, sheet.radius))
    built = dict(p, model=row.mode, index=row.index, depth=row.depth, parameters=params)
    return dict(state, neutral=h, station=sheet.stations, intrinsic=built)


def customize(state, p):
    gain = number(p.get('gain', 1), .1, 2)
    fullness = number(p.get('full', 0), -.7, .7)
    peak = number(p.get('peak', 0), -.7, .7)
    length = number(p.get('length', 1), .5, 1.5)
    center = number(p.get('center', .5), 0, 1)
    amount = number(p.get('region', 0), -.7, .7)
    x = 2*state['station']-1
    belly = (1-x*x).clip(0, 1)
    shape = fullness*belly + peak*x + (length-1)*4*belly*(1-belly)
    local = amount*np.exp(-.5*((state['station']-center)/.13)**2)
    return state['neutral']*gain*np.exp(shape+local)


def live(state, p):
    fit = state['fit']
    return fit['b'] + fit['direction']*customize(state, p)[:, None]


def preview(state, p):
    start = perf_counter()
    h = customize(state, p)
    elapsed = (perf_counter()-start)*1000
    fit = state['fit']
    top, surface = checked_surface(fit, h)
    metrics = Creases(fit['f']).measure(top)
    if 'reference' in state:
        target = state['reference']
        metrics.update(Evaluation(Source(*target), fit).validate(h))
        metrics['volume'] = round(100*(volume(*surface)/volume(*target)-1), 2)
    if 'rigid' in state:
        metrics['rigid'] = Evaluation(Source(*state['rigid']), fit).validate(h)['p95']
    metrics.update(peak=round(float(h.max()), 2), evalMs=round(elapsed, 3))
    return dict(state, morphology=p, top=top, surface=surface, metrics=metrics)
