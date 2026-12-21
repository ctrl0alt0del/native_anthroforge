"""Offline comparison of the original mesh, earlier preset and filtered base study."""
import json
import sys
from pathlib import Path

import numpy as np
from base_study import Creases
from part_exports import records
from preset_geometry import PRIMARY
from preset_study import read_case
from quality import shell
from ray_view import description, orientation, write_viewer
from review import encode


def panel(p, creases):
    sharp = creases.angles(p) > np.pi/4
    return dict(v=encode(p), edges=encode(creases.edges[sharp]), count=int(sharp.sum()))


def result(arrays, creases, row):
    key = row['method']
    model = row['model'].replace('_', ' ').title()
    preset = 'default' if row['index'] == '0' else '#'+row['index']
    base = panel(arrays[key+'_base'], creases)
    top = panel(arrays[key+'_top'], creases)
    if base['count'] != int(row['base_sharp']) or top['count'] != int(row['sharp']):
        raise ValueError('Scores do not match saved geometry')
    values = ('p95', 'outer95', 'shift95', 'rim95', 'volume_pct', 'crossings', 'below_floor')
    return dict(b=base, c=top, preset=model+' '+preset, **{k: float(row[k]) for k in values})


def packet(root, key, rows, guide):
    fit, (p, g) = read_case(root/'six-batch', key)
    b, f = fit['b'], fit['f']
    creases = Creases(f)
    with np.load(root/'base-study'/(key+'.npz')) as arrays:
        variants = {r['method']: result(arrays, creases, r) for r in rows if r['case'] == key}
    return dict(**description(key, guide), **orientation(p, fit['axis']), variants=variants,
                original=dict(v=encode(p), f=encode(g)), f=encode(f), vertices=len(b),
                shell=encode(shell(b, b, f)[1]), faces=len(g))


def viewer(root):
    output = root/'base-study'
    rows = records(output/'scores.csv')
    guides = {r['case']: r['guide'] for r in records(root/'six-batch/checkpoints.csv')}
    cases = {k: packet(root, k, rows, guides[k]) for k in PRIMARY}
    write_viewer(output, 'base_view', json.dumps(cases, separators=(',', ':')))


if __name__ == '__main__':
    viewer(Path(sys.argv[1]))
