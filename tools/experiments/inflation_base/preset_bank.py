"""Construction-only shape search on an already reconstructed membrane."""
from dataclasses import dataclass
from functools import cached_property
from time import perf_counter
from types import SimpleNamespace

import numpy as np
from anthroforge.application.membrane_strategies import LAWS, baseline
from scipy.optimize import least_squares
from scipy.sparse import csr_matrix
from scipy.stats import qmc

from anthroforge.core.tissue_settings import TissueInflation
from anthroforge.native import membrane_laws as laws
from anthroforge.native import membrane_profiles as profiles
from anthroforge.native import membrane_sections

FLOOR_MM = 0.1
DIMENSIONS = dict(EDGE_BAND=2, BETA=4, SUPERELLIPSE=3, SCREENED_POISSON=2,
                  IMPLICIT_LOBES=4, MEDIAL_SPOKES=2)
SAMPLES = qmc.Sobol(4, scramble=True, seed=3741).random_base2(7)


class Sheet:
    """Use SI lengths for the app laws. Captures have no accepted direction arrows."""

    def __init__(self, fit):
        self.a, self.b = fit['a']/1000, fit['b']/1000
        self.base = SimpleNamespace(counts=(len(self.a),))
        self.faces = fit['f']
        (i, j), self.rim = laws.sheet_edges(self.faces)
        lengths = np.linalg.norm(self.b[i]-self.b[j], axis=1)
        links = csr_matrix((lengths, (i, j)), shape=(len(self.b),)*2)
        self.distance = laws.rim_distance(links+links.T, self.rim)
        self.radius = np.percentile(self.distance[self.distance > 0], 95)
        self.axis = profiles.principal_axis(self.a, self.faces, self.a[self.rim[:, 0]])
        self.stations = profiles.stations(self.a, self.axis)
        self.lobe_stations = self.progress = self.stations
        self.screens = {}

    @cached_property
    def sections(self):
        return membrane_sections.coordinates(self.a, self.faces, self.rim, self.axis)

    @cached_property
    def operators(self):
        return laws.operators(self.b, self.faces)

    def screened(self, length):
        if length not in self.screens:
            self.screens[length] = laws.screened_poisson(self.operators, self.rim, length)
        return self.screens[length]

    @staticmethod
    def check_cancelled():
        pass


def settings(mode, x, radius):
    if x is None:
        return TissueInflation(mode=mode, amount=1.)
    power = 0.15 * 24**x[0]
    width = radius * 0.12 * 20**x[1]
    options = shape_options(mode, x, width)
    return TissueInflation(mode=mode, amount=1., power=power, **options)


def shape_options(mode, x, width):
    if mode == 'SCREENED_POISSON':
        return dict(screen_length=width)
    if mode == 'SUPERELLIPSE':
        return dict(apex=1.3*x[1]-.65, section_exponent=1.2 * 5**x[2])
    if mode == 'BETA':
        return dict(edge_width=width, peak=.15+.70*x[2], concentration=.25 * 64**x[3])
    if mode == 'IMPLICIT_LOBES':
        return dict(edge_width=width, lobe_spacing=x[2]/2, lobe_balance=.25 * 8**x[3])
    return dict(edge_width=width)


def observed_weights(fit):
    b, f = fit['b'], fit['f']
    p, q, r = b[f].transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(q-p, r-p), axis=1)
    w = np.bincount(f.ravel(), weights=np.repeat(area, 3), minlength=len(b))
    w *= fit['measured']
    if w.sum() <= 0 or not np.isfinite(w).all():
        raise ValueError("No measured support")
    return w/w.sum()


@dataclass(frozen=True)
class Candidate:
    mode: str
    index: int
    x: object
    height: np.ndarray
    depth: float
    residual: np.ndarray

    @property
    def rmse(self):
        return np.linalg.norm(self.residual)


class Score:
    def __init__(self, fit):
        self.sheet = Sheet(fit)
        self.w = observed_weights(fit)
        self.target = fit['thickness'] - FLOOR_MM
        self.norm = np.sqrt(self.w)
        self.reference = np.linalg.norm(self.target*self.norm)

    def evaluate(self, mode, index, x, discrete=False):
        params = settings(mode, x, self.sheet.radius)
        field = baseline(self.sheet, params)
        denom = np.dot(self.w*field, field)
        if denom <= 0:
            raise ValueError('No positive field on measured support')
        depth = max(0., np.dot(self.w*field, self.target)/denom)
        if discrete:
            step = self.reference/np.sqrt(denom)
            depth = step * np.clip(np.rint(depth/step*10), 1, 12)/10
        signal = depth*field
        return Candidate(mode, index, x, FLOOR_MM+signal, depth, self.norm*(signal-self.target))


def trial_points(mode, count):
    yield 0, None
    for idx, values in enumerate(SAMPLES[:count, :DIMENSIONS[mode]], 1):
        x = values.copy()
        if mode == 'SCREENED_POISSON':
            x[1] = (int(x[1]*8)+.5)/8
        yield idx, x


def family(score, mode, count):
    results, failures = [], set()
    for index, x in trial_points(mode, count):
        try:
            results.append(score.evaluate(mode, index, x))
        except ValueError as error:
            failures.add(str(error))
            if mode == 'SUPERELLIPSE' and index == 0:
                break
    return results, failures


def refine(score, seed):
    def residual(x):
        return score.evaluate(seed.mode, -1, x).residual

    fit = least_squares(residual, seed.x, bounds=(0., 1.), max_nfev=40)
    return score.evaluate(seed.mode, -1, fit.x), fit.status


def best(candidates):
    return min(candidates, key=lambda candidate: candidate.rmse)


def continuous(score, pool, warnings):
    successful = [best(pool)]
    for mode in LAWS:
        seeds = [row for row in pool if row.mode == mode and row.index > 0]
        if not seeds:
            continue
        try:
            candidate, status = refine(score, best(seeds))
            successful.append(candidate)
            if not status:
                warnings.add(mode + ' hit evaluation limit')
        except ValueError as error:
            warnings.add(mode+' refinement: '+str(error))
    return best(successful)


def bank(score, count):
    start = perf_counter()
    pool, warnings = [], set()
    for mode in LAWS:
        options, issues = family(score, mode, count)
        pool.extend(options)
        warnings.update(mode+' '+issue for issue in issues)
    elapsed = (perf_counter()-start)*1000
    return pool, warnings, elapsed
