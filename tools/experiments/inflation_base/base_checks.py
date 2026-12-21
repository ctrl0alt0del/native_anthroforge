"""Verify elevation invariants and test sensitivity to fresh area samples."""
import sys
import unittest
from pathlib import Path

import numpy as np
from base_filters import DepthField, thin_plate
from chart import norm
from depth import Source
from part_exports import records
from preset_bank import Sheet
from preset_geometry import PRIMARY
from preset_study import read_case
from quality import distances, samples, shell
from ray_checks import verify_height
from study import write_table


class BaseChecks(unittest.TestCase):
    def setUp(self):
        uv = np.array([(i, j) for i in range(5) for j in range(5)], dtype=float)
        f = [[i, i+5, i+1] for i in range(20) if i%5 < 4]
        faces = np.vstack((f, 24 - np.asarray(f)))
        z = uv @ [2., -1.] + 4.
        a = np.column_stack((uv, z))
        d = np.tile([0., 0., 1.], (len(a), 1))
        self.field = DepthField(dict(a=a, f=faces, b=a, axis=d[0], origin=np.zeros(3),
                                     divergence=0., direction=d))

    def test_plane(self):
        field = self.field
        for z in (field.smooth(2, True), field.smooth(1, False), field.anchored(2),
                  thin_plate(field.uv, field.z, 8)):
            np.testing.assert_allclose(z, field.z, atol=1e-9)

    def test_no_control_overflow(self):
        with self.assertRaises(ValueError):
            self.field.anchored(10)
        with self.assertRaises(ValueError):
            thin_plate(self.field.uv, self.field.z, 26)

    def test_off_ray(self):
        with self.assertRaises(ValueError):
            self.field.validate(self.field.b + [1, 0, 0])


def verify(field, arrays, row):
    name = row['method']
    b, c = arrays[name+'_base'], arrays[name+'_top']
    field.validate(b)
    field.validate(c)
    if name.startswith(('anchors', 'pinned')):
        np.testing.assert_array_equal(b[field.rim], field.b[field.rim])
    if name.endswith('volume') and float(row['volume_pct']) != 0.:
        raise ValueError('Volume calibration failed')
    if int(row['crossings']) or np.min(((c-b)*field.d).sum(1)) < .1-1e-9:
        raise ValueError('Invalid shell')
    verify_height(Sheet(dict(field.fit, b=b)), norm(c-b), row)


def retest(source, surface, seed):
    points = samples(source.p, source.g, 20000, seed)
    toward = distances(points, surface)
    away = source.distance(samples(*surface, 20000, seed+1))
    return round(max(np.percentile(toward, 95), np.percentile(away, 95)), 4)


def replay(root, key, rows):
    fit, target = read_case(root/'six-batch', key)
    field = DepthField(fit)
    source = Source(*target)
    with np.load(root/'base-study'/(key+'.npz')) as data:
        for row in rows:
            verify(field, data, row)
        for name in ('span', 'pinned-1', 'pinned-2'):
            surface = shell(data[name+'_base'], data[name+'_top'], field.f)
            for seed in (202601, 202603, 202605):
                yield dict(case=key, method=name, seed=seed, p95=retest(source, surface, seed))


def check(root):
    folder = root/'base-study'
    rows = records(folder/'scores.csv')
    points = []
    for key in PRIMARY:
        case = [r for r in rows if r['case'] == key]
        if len(case) != 28 or len({r['method'] for r in case}) != 28:
            raise ValueError('Unexpected trial count for '+key)
        points.extend(replay(root, key, case))
    write_table(folder/'resampled.csv', points)
    print('Verified', len(rows), 'presets and', len(points), 'fresh shell scores')


if __name__ == '__main__':
    check(Path(sys.argv.pop()))
    unittest.main()
