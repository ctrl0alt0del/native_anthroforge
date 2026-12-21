"""Compare smooth ray depths and sparse fits before rerunning the construction bank."""
import sys
from dataclasses import replace
from pathlib import Path

import igl
import numpy as np
from base_filters import DepthField
from chart import norm
from depth import Source, seed
from preset_bank import FLOOR_MM, Score, bank, best
from preset_geometry import PRIMARY
from preset_study import describe, read_case
from quality import crossings, distances, samples, shell, volume
from ray_compare import errors
from ray_inputs import read_mesh
from scipy.optimize import brentq
from study import write_table

VOLUME_TESTS = ('span', 'pinned-1', 'pinned-1-fair2', 'pinned-2-fair5')


def p95(values):
    return round(float(np.percentile(np.abs(values), 95)), 4)


class Creases:
    def __init__(self, faces):
        self.faces = faces
        edges, _, pairs = igl.edge_flaps(faces)[:3]
        use = (pairs >= 0).all(axis=1)
        self.edges = edges[use]
        self.i, self.j = pairs[use].T
        rim = np.isin(faces, igl.boundary_facets(faces)[0]).any(axis=1)
        self.near = rim[self.i] | rim[self.j]

    def angles(self, points):
        normals = igl.per_face_normals(points, self.faces, np.zeros(3))
        cos = (normals[self.i] * normals[self.j]).sum(1)
        return np.arccos(np.clip(cos, -1, 1))

    def bending(self, points):
        u, v = self.edges.T
        length = norm(points[u] - points[v])
        return 2 * (length @ self.angles(points)) / igl.doublearea(points, self.faces).sum()

    def measure(self, points):
        angles = self.angles(points)
        sharp = angles > np.pi/4
        return dict(sharp=int(sharp.sum()), rim_sharp=int(sum(sharp & self.near)),
                    bend=round(self.bending(points), 5), angle95=p95(np.degrees(angles)),
                    edges=len(angles))


def candidates(fit, spans, b, delta, span):
    desired = spans.high - (spans.low if span else delta)
    trial = dict(fit, b=b, thickness=desired, measured=spans.valid)
    score = Score(trial)
    pool, warnings, _ = bank(score, 32)
    if not pool:
        raise ValueError('No preset eligible for the modified base')
    issues = dict(below_floor=int(sum(spans.valid & (desired < FLOOR_MM))),
                  eligible=len(pool), issues=' | '.join(sorted(warnings)))
    return pool, issues, score


def match_volume(field, b, winner, score, target):
    signal = winner.height - FLOOR_MM

    def difference(scale):
        c = b + field.d * (FLOOR_MM + scale*signal)[:, None]
        return volume(*shell(b, c, field.f)) - target

    scale = brentq(difference, 0, 3)
    height = FLOOR_MM + scale*signal
    return replace(winner, depth=winner.depth*scale, height=height,
                   residual=score.norm*(scale*signal-score.target))


def picks(name, pool, bending):
    winner = best(pool)
    yield name, winner
    if name not in ('span', 'pinned-1', 'pinned-2', 'plate-16'):
        return
    for pct in (2, 5):
        allowed = winner.rmse * (1 + pct / 100)
        close = (row for row in pool if row.rmse <= allowed)
        yield f'{name}-fair{pct}', min(close, key=bending)


class Comparison:
    def __init__(self, root, key):
        self.key = key
        fit, target = read_case(root/'six-batch', key)
        self.field = DepthField(fit)
        folder = root/'ray-comparison'
        proxy = Source(*read_mesh(folder/(key.split('-')[1]+'.npz')))
        self.spans = seed(proxy, fit['b'], fit['f'], fit['direction'])
        with np.load(folder/(key+'-heights.npz')) as saved:
            self.reference = saved['span']
        self.source = Source(*target)
        self.points = samples(*target, 20000, 95001)
        self.creases = Creases(fit['f'])
        self.volume = volume(*target)
        self.arrays = {}

    def records(self, name, z):
        field = self.field
        b, delta = field.move(z)
        pool, issues, score = candidates(field.fit, self.spans, b, delta, name == 'span')

        def bending(row):
            return self.creases.bending(b + field.d * row.height[:, None])

        for tag, winner in picks(name, pool, bending):
            yield self.record(tag, winner, b, delta, issues)
            if tag in VOLUME_TESTS:
                same = match_volume(field, b, winner, score, self.volume)
                yield self.record(tag+'-volume', same, b, delta, issues)

    def record(self, name, winner, b, delta, issues):
        field = self.field
        if name == 'span' and not np.array_equal(self.reference, winner.height):
            raise ValueError('Original preset replay differs')
        c = b + field.d * winner.height[:, None]
        field.validate(c)
        self.arrays[name+'_base'] = b
        self.arrays[name+'_top'] = c
        return dict(case=self.key, method=name, **describe(winner), **issues,
                    **self.metrics(b, c, delta, winner.height))

    def metrics(self, b, c, delta, height):
        field, fit = self.field, self.field.fit
        surface = shell(b, c, field.f)
        toward = distances(self.points, surface)
        away = self.source.distance(samples(*surface, 20000, 95002))
        shell_score = errors(toward, away, crossings(*surface))
        shift = delta + height - fit['thickness']
        change = volume(*surface) / self.volume - 1
        base = {'base_'+k: v for k, v in self.creases.measure(b).items()}
        return dict(**base, **self.creases.measure(c), **shell_score,
                    shift95=p95(delta), rim95=p95(delta[field.rim]),
                    outer95=p95(shift[fit['measured']]), volume_pct=round(100*change, 3))


def run(root):
    output = root/'base-study'
    output.mkdir(exist_ok=True)
    rows = []
    for key in PRIMARY:
        study = Comparison(root, key)
        for name, z in study.field.variants():
            rows.extend(study.records(name, z))
        print(key, len(rows), flush=True)
        np.savez(output/(key+'.npz'), **study.arrays)
        write_table(output/'scores.csv', rows)


if __name__ == '__main__':
    run(Path(sys.argv[1]))
