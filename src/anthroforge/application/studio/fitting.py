"""Fit once to an aligned reference. Topology is always the supplied footprint's."""
from dataclasses import dataclass

import numpy as np

from .chart import Chart, basis, projection, unit, validate_footprint, verify_chart
from .depth import Source, Spans, seed
from .quality import crossings, distances, samples, shell
from .transport import relax


@dataclass(frozen=True)
class Fit:
    chart: Chart
    origin: np.ndarray
    direction: np.ndarray
    spans: Spans

    @property
    def base(self):
        return self.origin + self.direction * self.spans.low[:, None]

    @property
    def thickness(self):
        return self.spans.high - self.spans.low

    def inflate(self, amount):
        if not np.isfinite(amount) or amount < 0:
            raise ValueError("Expected finite nonnegative inflation")
        return self.base + self.direction * (self.thickness * amount)[:, None]

    def surface(self, f):
        return shell(self.base, self.inflate(1.), f)


def projections(root):
    offsets = np.mgrid[-1:2, -1:2].reshape(2, -1).T * .45
    for k in dict.fromkeys((root.divergence, 0., root.divergence * 1.8)):
        for delta in offsets:
            axis = unit(root.axis + basis(root.axis) @ delta)
            yield Chart(root.origin, axis, k)


def candidate(source, a, f, rim, chart):
    verify_chart(chart.project(a), f, rim)
    d = chart.rays(a)
    fit = Fit(chart, a, d, seed(source, a, f, d))
    chart.project(fit.base)
    return fit


def loss(d):
    return np.mean(d) + .22 * np.percentile(d, 95) + .18 * np.percentile(d, 99)


def score(fit, source, points, f):
    surface = fit.surface(f)
    observed = distances(points, surface)
    invented = source.distance(samples(*surface, len(points)//2, 7703))
    return loss(observed) + .85 * loss(invented) + .25 * fit.spans.gaps.mean()


def initial(source, a, f, rim, points):
    root = projection(a, f)
    for chart in projections(root):
        try:
            fit = candidate(source, a, f, rim, chart)
        except ValueError:
            continue
        yield score(fit, source, points, f), fit


def adjusted(source, a, f, rim, points, ranked):
    for _, fit in ranked[:3]:
        try:
            moved = relax(a, f, fit.chart, points, 8)
            trial = candidate(source, moved, f, rim, fit.chart)
        except ValueError:
            continue
        yield score(trial, source, points, f), trial


def fit_base(a, f, p, g):
    rim = validate_footprint(a, f)
    source = Source(p, g)
    points = samples(p, g, 6400, 1741)
    proposals = list(initial(source, a, f, rim, points))
    proposals.sort(key=lambda row: row[0])
    proposals.extend(list(adjusted(source, a, f, rim, points, proposals)))
    for _, fit in sorted(proposals, key=lambda row: row[0]):
        if not crossings(*fit.surface(f)):
            return fit
    raise ValueError("No valid single projection for this footprint and reference")
