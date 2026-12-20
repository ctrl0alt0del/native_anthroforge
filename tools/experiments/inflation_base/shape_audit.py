"""Inspect local ray changes, original geometry and checked decimated OBJ outputs."""
import sys
from pathlib import Path

import igl
import numpy as np
from depth import Source
from part_exports import records, verified_obj
from preset_geometry import PRIMARY
from preset_study import read_case
from quality import crossings
from shape_study import measure
from study import write_table


def bending(p, g):
    n = igl.per_face_normals(p, g, np.zeros(3))
    e, _, ef = igl.edge_flaps(g)[:3]
    if np.any(ef < 0):
        raise ValueError('Open edge in surface')
    lengths = np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1)
    tangent = np.cross(n[ef[:, 0]], n[ef[:, 1]])
    cos = np.einsum('ij,ij->i', n[ef[:, 0]], n[ef[:, 1]])
    turn = np.arctan2(np.linalg.norm(tangent, axis=1), cos)
    return 2*np.dot(lengths, turn)/igl.doublearea(p, g).sum()


def ray_events(fit, current, original, working):
    both = fit['measured'] & current['measured']
    change = abs(fit['thickness']-current['thickness'])*both
    indices = np.union1d(np.flatnonzero(change > 2.), [change.argmax()])
    rays = fit['b'][indices], fit['direction'][indices]
    before, after = (Source(*mesh).hits(*rays) for mesh in (original, working))
    for i, raw, reduced in zip(indices, before, after, strict=True):
        if abs(abs(np.ptp(raw)-np.ptp(reduced))-change[i]) > .001:
            raise ValueError('Inconsistent ray spans')
        yield dict(vertex=i, delta_mm=round(change[i], 5), count_changed=len(raw) != len(reduced),
                   original=' '.join(f'{x:.5f}' for x in raw),
                   filtered=' '.join(f'{x:.5f}' for x in reduced))


def inspect(root, folder, key):
    fit, original = read_case(root, key)
    with np.load(folder/(key+'-filtered.npz')) as src:
        working = src['p'], src['g']
    if crossings(*working):
        raise ValueError('Working surface intersects itself')
    verified_obj(folder/(key+'-filtered.obj'), *working)
    current = measure(fit, working)
    events = [dict(case=key, **row) for row in ray_events(fit, current, original, working)]
    rough = dict(case=key, original=round(bending(*original), 6),
                 filtered=round(bending(*working), 6), measured=int(sum(fit['measured'])),
                 common=int(sum(fit['measured'] & current['measured'])))
    return rough, events


def audit(root, folder):
    scores, events = [], []
    passed = {r['case'] for r in records(folder/'guard-fixed.csv') if r['screen'] == 'True'}
    for key in PRIMARY:
        if key in passed:
            score, cases = inspect(root, folder, key)
            scores.append(score)
            events.extend(cases)
    write_table(folder/'guard-rays.csv', events)
    write_table(folder/'guard-bending.csv', scores)


if __name__ == '__main__':
    audit(*map(Path, sys.argv[1:]))
