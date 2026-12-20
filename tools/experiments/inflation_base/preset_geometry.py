"""Rank the 32-preset bank by mesh distance for one placement per component."""
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
from depth import Source
from preset_bank import Score, bank
from preset_study import describe, geometry, read_case
from quality import distances, samples, shell
from study import write_table

PRIMARY = ('saved-FMA13398', 'saved-FMA13377', 'saved-FMA13336', 'saved-FMA32547',
           'saved-FMA22354', 'g1-FMA79979', 'g1-FMA13375', 'g2-FMA34682')


def cost(fit, target, points, row):
    b, f = fit['b'], fit['f']
    proposed = shell(b, b+fit['direction']*row.height[:, None], f)
    to_shell = distances(points, proposed)
    to_mesh = target.distance(samples(*proposed, len(points), 21034))
    return max(np.percentile(to_shell, 95), np.percentile(to_mesh, 95))


def compete(fit, mesh, rows):
    target = Source(*mesh)
    points = samples(*mesh, 2048, 21033)
    results = [(cost(fit, target, points, candidate), candidate) for candidate in rows]
    return min(results, key=lambda pair: pair[0])


def benchmark(root, key):
    fit, target = read_case(root, key)
    pool, _, _ = bank(Score(fit), 32)
    start = perf_counter()
    p95, winner = compete(fit, target, pool)
    elapsed = perf_counter()-start
    quality = geometry(target, fit, winner.height)
    print(key, winner.mode, winner.index, quality, round(elapsed, 2), flush=True)
    return dict(case=key, **describe(winner), candidates=len(pool), seconds=round(elapsed, 3),
                selection_p95=round(p95, 4), **quality)


if __name__ == '__main__':
    root, output = map(Path, sys.argv[1:])
    output.mkdir(exist_ok=True, parents=True)
    write_table(output/'preset-geometry.csv', [benchmark(root, key) for key in PRIMARY])
