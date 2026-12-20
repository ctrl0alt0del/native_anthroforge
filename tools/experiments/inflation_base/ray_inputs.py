"""Reuse verified six-batch geometry and reduce new targets once per source part."""
import sys
from pathlib import Path

import numpy as np
from part_exports import records
from preset_geometry import PRIMARY
from preset_study import read_case
from shape_guard import choose
from shape_study import screen, shape_metrics
from study import write_table

from anthroforge.native.mesh import GeometryEngine


def placements(root, output):
    for row in records(root/'six-batch/checkpoints.csv'):
        if row['state'] in ('measured', 'review'):
            key = row['case']
            yield key, 'primary' if key in PRIMARY else row['state']
    for row in records(output/'components/separate-parts.csv'):
        if row['status'] == 'fit':
            yield row['case'], 'additional'


def load(root, output, key):
    if '-part-' not in key:
        return read_case(root/'six-batch', key)
    folder = output/'components'
    with np.load(folder/(key+'.npz')) as source, np.load(folder/(key+'.fit.npz')) as fit:
        if any(not np.array_equal(fit[k], source[k]) for k in ('a', 'f')):
            raise ValueError('Separate footprint changed')
        return dict(fit), (source['p'], source['g'])


def targets(root, output):
    groups = {}
    for key, _ in placements(root, output):
        groups.setdefault(key.split('-', 1)[1], []).append(key)
    for name, keys in groups.items():
        anchor = next((k for k in keys if k in PRIMARY), keys[0])
        _, target = load(root, output, anchor)
        for key in keys:
            _, other = load(root, output, key)
            if not all(np.array_equal(a, b) for a, b in zip(target, other, strict=True)):
                raise ValueError(f'Inconsistent source across checkpoints for {name}')
        yield name, anchor, target


def read_mesh(path):
    with np.load(path) as data:
        return data['p'], data['g']


def reduce_source(engine, root, key, target, attempts):
    if key not in PRIMARY:
        return choose(engine, target, attempts, key)
    folder = root/'part-study/guarded'
    mesh = read_mesh(folder/(key+'-filtered.npz'))
    audit = next(r for r in records(folder/'guard-fixed.csv') if r['case'] == key)
    stats = shape_metrics(target, mesh, audit['closed'] == 'True')
    if not screen(stats):
        raise ValueError('Working surface no longer passes')
    attempts.append(dict(case=key, percent=audit['percent'], passes=audit['passes'],
                         screen=True, **stats))
    return mesh, stats


def prepare(engine, root, output, name, key, target):
    attempts = []
    try:
        working, stats = reduce_source(engine, root, key, target, attempts)
        if working is not None:
            np.savez(output/(name+'.npz'), p=working[0], g=working[1])
    except ValueError as error:
        attempts.append(dict(case=key, screen=False, reason=str(error)))
    return [dict(source=name, original_faces=len(target[1]), **r) for r in attempts]


def run(root):
    engine = GeometryEngine()
    folder = root/'ray-comparison'
    audits = []
    for name, key, target in targets(root, folder):
        print(name, flush=True)
        audits.extend(prepare(engine, root, folder, name, key, target))
        write_table(folder/'ray-sources.csv', audits)


if __name__ == '__main__':
    run(Path(sys.argv[1]))
