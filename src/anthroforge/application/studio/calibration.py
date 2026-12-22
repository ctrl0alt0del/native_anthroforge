"""Screen construction candidates against independent, full-resolution observations."""
from dataclasses import replace

import numpy as np

from anthroforge.core.inflation_modes import DIRECTIONAL
from anthroforge.core.membrane_shape import NeutralProfile

from .. import membrane_elevation, membrane_field
from ..membrane_definition import fade
from . import depth, geometry, preset_bank, quality, reduction
from .base_filters import DepthField
from .bridges import scalar
from .preset_bank import FLOOR_MM


def check(cancel):
    if cancel.is_set():
        raise InterruptedError("Studio calculation cancelled.")


def footprint(doc, resources, preview, reference, cancel):
    _, mesh = membrane_field.sheet(doc, resources, preview.surface, preview.mesh, cancel.handle)
    region = mesh.array(0)*1000, mesh.array(3).astype(np.int64)
    key = membrane_elevation.binding(doc, preview.surface, preview.mesh)
    return dict(preview=preview, binding=key, regions=[region], reference=reference)


def working(engine, reference, cancel):
    attempts = []
    for percent, smooth in ((5, 12), (5, 0), (15, 12), (2, 12)):
        check(cancel)
        try:
            mesh, closed = reduction.guarded(engine, reference, percent, smooth)
            row = reduction.shape_metrics(reference, mesh, closed)
            attempts.append(dict(row, percent=percent, smooth=smooth))
            if reduction.screen(row):
                return mesh, attempts
        except ValueError as exc:
            attempts.append(dict(error=str(exc), percent=percent, smooth=smooth))
    return reference, attempts


def rank(engine, state, cancel, reduce=True):
    reference, fit = state['reference'], state['fit']
    mesh, reports = working(engine, reference, cancel) if reduce else (reference, [])
    observed = depth.seed(depth.Source(*mesh), fit['b'], fit['f'], fit['direction'])
    score = preset_bank.Score(dict(fit, thickness=observed.high, measured=observed.valid))
    pool, warnings, elapsed = preset_bank.bank(score, 32, lambda: check(cancel))
    allowed = [row for row in pool if row.mode not in DIRECTIONAL or state['preview'].surface.arrows]
    if not allowed:
        raise ValueError('No compatible inflation family. Check the footprint and placement.')
    changed = int(np.count_nonzero(observed.count != state['spans'].count))
    return dict(state, observed=observed, sheet=score.sheet, pool=sorted(allowed, key=lambda r:r.rmse),
                warnings=sorted(warnings), scoring_ms=elapsed, reduction=reports,
                working_faces=len(mesh[1]), interval_changes=changed)


def profile(state, row, detail=0., rim=.1, fair=.5):
    sheet = state['sheet']
    x = sheet.distance/sheet.radius
    h = row.height+(scalar(rim, FLOOR_MM, 5)-FLOOR_MM)*(1-fade(x/.3))
    if fair:
        field = DepthField(state['fit'])
        h = field.filter_values(h, scalar(fair, 0, 2), (x > 0) & (x < .5))
    h = np.maximum(h, FLOOR_MM)
    obs, full = state['observed'], state['spans']
    valid = obs.valid & full.valid & (full.count == 2) & (obs.count == 2)
    valid &= (obs.high > FLOOR_MM) & (full.high > FLOOR_MM)
    return h + scalar(detail, 0, 1)*np.where(valid, obs.high-h, 0.)*fade(x/.15)


def material(state, row, **settings):
    fit, sheet, key = state['fit'], state['sheet'], state['binding']
    h = profile(state, row, **settings)
    _, shell = geometry.checked_surface(fit, h)
    error = quality.compare(state['reference'], shell)
    law = preset_bank.settings(row.mode, row.x, sheet.radius)
    law = replace(law, amount=(row.depth+FLOOR_MM)*.001, minimum=.0001, spoke_split=0., spoke_tilt=0.)
    place = membrane_elevation.encode(key, fit['a']*.001, fit['f'],
                                      (fit['b']-fit['a'])*.001, fit['direction'])
    neutral = NeutralProfile(key, row.mode, law.amount, tuple((h*.001).tolist()),
                             tuple(sheet.stations.clip(0, 1).tolist()))
    return dict(law=law, placement=place, neutral=neutral, preset=row.index,
                error=error, p95=float(error[:, 2].max()), shell=shell)


def shortlist(pool):
    families = set()
    for i, row in enumerate(pool):
        if i < 5 or row.mode not in families:
            yield row
        families.add(row.mode)


def recommend(state, cancel, **options):
    results, errors = [], []
    for row in shortlist(state['pool']):
        check(cancel)
        try:
            results.append(material(state, row, **options))
        except ValueError as exc:
            errors.append(f"{row.mode} {row.index} · {exc}")
    if not results:
        raise ValueError("No valid shell. Revise elevation. " + " ".join(errors))
    return min(results, key=lambda r: r['p95']), errors
