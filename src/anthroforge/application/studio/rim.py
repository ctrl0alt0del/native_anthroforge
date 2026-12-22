"""Repair isolated projection artifacts once, before pinned smoothing and authored edits."""
from collections import Counter
from dataclasses import dataclass

import numpy as np

from .base_filters import DepthField
from .chart import norm, orientation, unit, verify_chart
from .quality import crossings

# Studio trial settings. Angles are degrees. Length limits scale with the fitted chart.
MIN_TURN = 45.
MIN_EXCESS = 25.
MIN_IMPROVEMENT = 10.
EDGE_STEPS = 64


def turns(points):
    edges = unit(np.diff(points, axis=-2))
    dots = (edges[..., 1:, :]*edges[..., :-1, :]).sum(-1)
    return np.degrees(np.arccos(dots.clip(-1., 1.)))


def windows(field):
    rim = field.rim
    if len(rim) < 5:
        return
    indices = rim[(np.arange(len(rim))[:, None]+np.arange(-2, 3)) % len(rim)]
    current = turns(field.b[indices[:, 1:4]])[:, 0]
    original = turns(field.fit['a'][indices[:, 1:4]])[:, 0]
    for k in np.argsort(-current, kind='stable'):
        if current[k] >= MIN_TURN and current[k]-original[k] >= MIN_EXCESS:
            yield indices[k]


def samples(points):
    return np.vstack([np.linspace(a, b, EDGE_STEPS+1)
                      for a, b in zip(points[:-1], points[1:], strict=True)])


def split_at(row, limit):
    return len(row) >= 4 and len(row) % 2 == 0 and np.max(np.diff(row)[1::2]) > limit


def jumps(rows, limit):
    for a, b in zip(rows[:-1], rows[1:], strict=True):
        if not len(a) or not len(b) or len(a) % 2 or len(b) % 2:
            continue
        if abs(a[0]-b[0]) > limit and (split_at(a, limit) or split_at(b, limit)):
            return True
    return False


def evidence(field, spans, source, ids):
    i, j, k = ids
    if spans.count[j] == 0 and spans.valid[[i, k]].all() and (spans.count[[i, k]] == 2).all():
        return 'miss'
    if not spans.valid[ids].all():
        return 'uncertain'
    points = samples(field.b[ids])
    rows = source.hits(points, field.chart.rays(points))
    return 'jump' if jumps(rows, field.pitch*.5) else 'measured'


def propose(field, source, ids, kind):
    i, j, k = ids
    lengths = norm(np.diff(field.uv[ids], axis=0))
    t = lengths[0]/lengths.sum()
    if kind == 'miss':
        depth = (1-t)*field.z[i] + t*field.z[k]
        distance = (depth-field.z[j])/(field.d[j] @ field.chart.axis)
        return field.b[j] + distance*field.d[j]
    chord = (1-t)*field.b[i] + t*field.b[k]
    return source.tree.squared_distance(source.p, source.g, chord[None])[2][0]


@dataclass(frozen=True)
class Quality:
    angles: np.ndarray
    mean: float
    p95: float
    peak: float

    def improves(self, old):
        return (self.angles[1] <= old.angles[1]-MIN_IMPROVEMENT
                and self.angles.max() <= old.angles.max()
                and norm(self.angles) < norm(old.angles)
                and self.mean < old.mean and self.p95 < old.p95 and self.peak <= old.peak)


def measure(points, source):
    errors = source.distance(samples(points[1:4]))
    return Quality(turns(points), errors.mean(), np.percentile(errors, 95), errors.max())


def admissible(field, points):
    try:
        uv = field.chart.project(points)
        verify_chart(uv, field.f, field.rim)
    except ValueError:
        return False
    before = orientation(*field.uv[field.f].transpose(1, 0, 2))
    after = orientation(*uv[field.f].transpose(1, 0, 2))
    return bool(np.all(after >= .2*before) and not crossings(points, field.f))


def metrics(q):
    return dict(turn=round(q.angles[1], 2), mean=round(q.mean, 4), p95=round(q.p95, 4))


def assess(field, source, points, trial, window):
    if norm(np.diff(trial[window[1:4]], axis=0)).min() <= 1e-10:
        return 'geometry', None
    old, new = measure(points[window], source), measure(trial[window], source)
    if not new.improves(old):
        return 'quality', None
    if not admissible(field, trial):
        return 'geometry', None
    return 'accepted', dict(before=metrics(old), after=metrics(new))


def attempt(field, source, points, window, kind):
    ids = window[1:4]
    j = ids[1]
    trial = points.copy()
    trial[j] = propose(field, source, ids, kind)
    shift = norm(trial[j]-points[j])
    if not np.isfinite(shift) or shift > 1.5*field.pitch:
        return 'travel', None
    status, row = assess(field, source, points, trial, window)
    if row:
        points[j] = trial[j]
        row.update(kind=kind, ids=ids, original=field.b[ids], shift=round(shift, 4))
    return status, row


def candidates(field, spans, source, counts):
    for window in windows(field):
        kind = evidence(field, spans, source, window[1:4])
        counts[kind] += 1
        if kind in ('miss', 'jump'):
            yield window, kind


def correct(raw, spans, source):
    field = DepthField(raw)
    points = field.b.copy()
    changes, used, counts = [], set(), Counter()
    for window, kind in candidates(field, spans, source, counts):
        if window[2] in used:
            counts['overlap'] += 1
            continue
        status, row = attempt(field, source, points, window, kind)
        counts[status] += 1
        if row:
            changes.append(row)
            used.update(window)
    adjusted = dict(raw, b=points, direction=field.chart.rays(points)) if changes else raw
    return adjusted, dict(changes=changes, counts=counts)
