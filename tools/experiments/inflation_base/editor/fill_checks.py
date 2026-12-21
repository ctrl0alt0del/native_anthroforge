"""Checks for the studio's optional support construction and isolated replay."""
import json
import unittest
from itertools import product
from urllib.error import HTTPError

import numpy as np
from manifold3d import Manifold
from quality import volume

from . import bridges
from .checks import URL, run_step


def box(center):
    return np.array(list(product((-10., 10.), repeat=3))) + center


def span():
    left = dict(sources=['left', 'extra'])
    right = dict(sources=['right'])
    return dict(groups=[left, right], links=[dict(enabled=True, sections=[])])


def elevation_handles():
    return [
        dict(index=1711, radius=60, delta=[-4.49, -1.17, .96]),
        dict(index=1027, radius=45, delta=[.55, -1.5, 1.7]),
        dict(index=2182, radius=25, delta=[.65, .44, .9]),
        dict(index=743, radius=22, delta=[.2, -.5, 1.55]),
    ]


class FillTests(unittest.TestCase):
    def setUp(self):
        self.sources = dict(left=box([0, 0, 0]), right=box([80, 0, 0]), extra=box([5, 0, 0]))
        self.config = span()

    def test_group_is_unordered_and_cuts_intersect_edges(self):
        row = self.config['groups'][0]
        row['cut'] = dict(axis='X', above=True, at=4.5)
        a = bridges.group(row, self.sources)
        self.assertAlmostEqual(a[:, 0].min(), 4.5)
        row['sources'].reverse()
        np.testing.assert_array_equal(a, bridges.group(row, self.sources))

    def test_waist_remains_instead_of_being_swallowed_by_one_hull(self):
        full = next(bridges.spans(self.config, self.sources))
        waist = dict(position=.5, width=.4, depth=.5, offset=[0, 0, 0])
        self.config['links'][0]['sections'] = [waist]
        narrow = next(bridges.spans(self.config, self.sources))
        self.assertLess(narrow.volume(), full.volume())
        self.assertEqual(len(narrow.decompose()), 1)
        self.assertFalse(narrow.ray_cast([40, 8, -30], [40, 8, 30]))
        self.assertTrue(full.ray_cast([40, 8, -30], [40, 8, 30]))

    def test_no_unknown_sources_empty_links_or_reversed_sections(self):
        cases = [span() for _ in range(3)]
        cases[0]['groups'][0]['sources'] = ['future']
        cases[1]['links'][0]['enabled'] = False
        cases[2]['links'][0]['sections'] = [dict(position=.8), dict(position=.2)]
        for config in cases:
            with self.assertRaises(ValueError):
                list(bridges.spans(config, self.sources))

    def test_union_is_one_exterior_and_protects_openings(self):
        guide = bridges.arrays(Manifold.cube((25, 25, 25), True))
        v = guide[0].copy()
        filled = bridges.build(guide, self.config, self.sources)
        self.assertGreater(volume(*filled), volume(*guide))
        self.assertEqual(len(bridges.solid_mesh(*filled).decompose()), 1)
        np.testing.assert_array_equal(guide[0], v)
        self.config['openings'] = [[[40, 0, -30], [40, 0, 30]]]
        with self.assertRaisesRegex(ValueError, 'obstructed'):
            bridges.build(guide, self.config, self.sources)

    def test_disabled_gap_is_omitted(self):
        self.config['groups'].append(dict(sources=['left']))
        self.config['links'].append(dict(enabled=False))
        self.assertEqual(len(list(bridges.spans(self.config, self.sources))), 1)


@unittest.skipUnless(URL, 'Set VCP_STUDIO_URL for the six-checkpoint study')
class LatissimusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from urllib.request import urlopen

        with urlopen(URL+'/catalogue', timeout=30) as response:
            rows = json.load(response)['fillSources'][2]
        names = {r['name']: r['id'] for r in rows}
        ribs = [names['Right '+i+' rib'] for i in ('sixth', 'seventh', 'eighth')]
        groups = [dict(sources=ribs, cut=dict(axis='Y', above=True, at=-55)),
                  dict(sources=[names['Right humerus']], cut=dict(axis='X', above=True, at=-260))]
        cls.fill = dict(groups=groups, links=[dict(enabled=True, sections=[])],
                        openings=[[[-188, -500, 1190], [-188, 500, 1190]]])
        cls.src = run_step('source', id='FMA13358')
        cls.placed = run_step('place', cls.src, layer=2, mode='atlas', part=1, repair=True)
        cls.filled = run_step('pose', cls.placed, **cls.placed['pose'], fill=cls.fill)

    def test_clear_and_failed_edits_preserve_checkpoint(self):
        before = self.placed['meshes']['guide']
        self.assertEqual(before, self.filled['meshes']['originalGuide'])
        self.assertNotEqual(before, self.filled['meshes']['guide'])
        self.assertGreater(self.filled['addedMl'], 0)
        with self.assertRaises(HTTPError):
            run_step('pose', self.filled, layer=0, mode='atlas', fill=self.fill)
        with self.assertRaises(HTTPError):
            run_step('outline', self.filled, saved=True)
        cleared = run_step('pose', self.filled, layer=2, mode='atlas')
        self.assertEqual(before, cleared['meshes']['guide'])
        self.assertNotIn('bridge', cleared['meshes'])

    def test_project_replay_and_verify_filled_guide(self):
        outline = run_step('outline', self.filled, axis=[-.28, 1., -.15], reach=58)
        handles = elevation_handles()
        base = run_step('base', outline, region=0, smooth=1, handles=handles, soften=True)
        bank = run_step('score', base, smooth=1, handles=handles, reduce=False)
        p = dict(preset=bank['bank']['winner'], rim=.1, detail=0, fair=.5)
        tuned = run_step('customize', bank, **p)
        self.assertLess(tuned['metrics']['p95'], 5)
        final = run_step('audit', tuned)
        self.assertTrue(final['audit']['bones'])
        self.assertEqual(final['audit']['contacts'], [])
        self.assertEqual(final['meshes']['guide']['f'], final['meshes']['final']['f'])
        self.check_restore(final['recipe'], tuned)

    def test_close_scapular_notch(self):
        disk = run_step('outline', self.filled, axis=[-.28, 1., -.15], reach=58)
        points = [[-73.48, 7.95, 1225.89], [-72.25, -.37, 1224.89]]
        with self.assertRaises(HTTPError):
            run_step('paint', disk, tool='close', ends=[2179, 2179], points=points)
        result = run_step('paint', disk, tool='close', ends=[2179, 2173], points=points)
        self.assertEqual(len(result['glancing']), 48)
        self.assertEqual(result['meshes']['region0']['faces'], 4158)
        self.assertEqual(result['meshes']['guide'], disk['meshes']['guide'])
        fit = run_step('base', result, region=0, smooth=1, soften=True, handles=[],
                       seedHandles=elevation_handles(), reduce=False)
        self.assertEqual(result['meshes']['region0'], fit['meshes']['foot'])
        self.check_painted_fit(fit)

    def check_painted_fit(self, fit):
        self.assertEqual(len(fit['elevation']['handles']), 4)
        bank = run_step('score', fit, **fit['elevation'])
        tuned = run_step('customize', bank, preset='EDGE_BAND-3', rim=.1, detail=0, fair=.5)
        self.assertLess(tuned['metrics']['p95'], 4.2)
        final = run_step('audit', tuned, gain=1.5)
        self.assertEqual(final['audit']['contacts'], [])
        self.assertGreater(final['audit']['minimum_mm'], 0)
        self.check_restore(final['recipe'], final)

    def check_restore(self, data, tuned):
        restored = run_step('restore', body=json.dumps(data).encode())
        for key in ('guide', 'base', 'surface', 'bridge'):
            self.assertEqual(restored['meshes'][key], tuned['meshes'][key])
        with self.assertRaises(HTTPError):
            run_step('restore', body=json.dumps(dict(data, originalGuide='stale')).encode())


if __name__ == '__main__':
    unittest.main()
