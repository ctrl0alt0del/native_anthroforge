"""Exercise topology edits without relying on the study atlas."""
import unittest

import igl
import numpy as np

from . import painting


def grid():
    points = np.array([[x, y, 0.] for y in range(9) for x in range(9)])
    faces = []
    for j in range(8):
        for i in range(8):
            k = 9*j+i
            faces.extend([[k, k+1, k+10], [k, k+10, k+9]])
    return points, np.array(faces)


def closure(state, start, end):
    v = state['regions'][0][0]
    ids = [np.flatnonzero((v == p).all(1))[0] for p in (start, end)]
    return dict(tool='close', ends=ids, points=[start, end])


class PaintingTests(unittest.TestCase):
    def setUp(self):
        v, f = self.guide = grid()
        self.centers = v[f].mean(1)
        x, y, _ = self.centers.T
        self.full = (x > 1) & (x < 7) & (y > 1) & (y < 7)
        self.notch = (x > 3) & (x < 5) & (y > 3)
        ids = np.flatnonzero(self.full & ~self.notch)
        self.state = painting.snapshot(dict(guide=self.guide), ids, '')
        self.cut = closure(self.state, [3, 7, 0], [5, 7, 0])

    def test_cut_is_symmetric_and_preserves_original(self):
        before = self.state['paint']['faces'].copy()
        for order in (1, -1):
            p = dict(self.cut, ends=self.cut['ends'][::order], points=self.cut['points'][::order])
            result = painting.edit(self.state, p)
            self.assertEqual(sorted(result['paint']['faces']), np.flatnonzero(self.full).tolist())
            np.testing.assert_array_equal(before, self.state['paint']['faces'])
            self.assertIs(result['guide'], self.guide)

    def test_curve_changes_route(self):
        x, y, _ = self.centers.T
        ids = np.flatnonzero(self.full & ~((x > 2) & (x < 6) & (y > 3)))
        state = painting.snapshot(dict(guide=self.guide), ids, '')
        cut = closure(state, [2, 7, 0], [6, 7, 0])
        bend = [[2, 7, 0], [3, 7, 0], [3, 6, 0], [5, 6, 0], [6, 7, 0]]
        straight = painting.edit(state, cut)
        curved = painting.edit(state, dict(cut, points=bend))
        self.assertLess(len(curved['paint']['faces']), len(straight['paint']['faces']))

    def test_reject_invalid_ends(self):
        rim = painting.display(self.state)['rim']
        for ids in ([1, 1], [999, 0], rim[:2], [1., 2.]):
            with self.assertRaises(ValueError):
                painting.edit(self.state, dict(self.cut, ends=ids))

    def test_paint_then_erase_one_face(self):
        one = np.flatnonzero(self.full & self.notch)[0]
        p = dict(tool='add', points=self.centers[[one]], radius=.5)
        new = painting.edit(self.state, p)
        self.assertIn(one, new['paint']['faces'])
        old = painting.edit(new, dict(p, tool='erase'))
        np.testing.assert_array_equal(old['paint']['faces'], self.state['paint']['faces'])

    def test_blank_and_disconnected_strokes(self):
        start = painting.start(dict(guide=self.guide), dict(blank=True))
        self.assertEqual(painting.display(start)['rim'], [])
        p = dict(tool='add', points=self.centers[:1], radius=1.)
        added = painting.edit(start, p)
        self.assertTrue(len(painting.display(added)['rim']))
        with self.assertRaisesRegex(ValueError, 'connected'):
            painting.edit(added, dict(p, points=self.centers[-1:]))
        with self.assertRaisesRegex(ValueError, 'guide'):
            painting.edit(added, dict(p, points=[[0, 0, .1]]))

    def test_erase_rejects_hole_and_full_removal(self):
        for radius in (.5, 50):
            p = dict(tool='erase', points=[[2.5, 2.3, 0]], radius=radius)
            with self.assertRaises(ValueError):
                painting.edit(self.state, p)

    def test_clipped_subtriangles_snap_to_parents(self):
        patch = igl.upsample(*self.state['regions'][0], 1)
        old = dict(self.state, regions=[patch])
        result = painting.start(old, dict(region=0))
        np.testing.assert_array_equal(self.state['paint']['faces'], result['paint']['faces'])
        self.assertEqual(len(old['regions'][0][1]), 4*len(result['paint']['faces']))

    def test_thin_double_layer_only_paints_hit_side(self):
        v, f = self.guide
        both = np.vstack((v, v+[0, 0, .1])), np.vstack((f, f+len(v)))
        ids = painting.brush(both, self.centers[:1], 3.)
        self.assertLess(ids.max(), len(f))
