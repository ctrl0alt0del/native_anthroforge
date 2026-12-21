"""Run offline geometry checks and, with VCP_STUDIO_URL, one real service round trip."""
import base64
import json
import os
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np

from . import geometry, inflation, recipe

URL = os.getenv('VCP_STUDIO_URL')


class MaterialTests(unittest.TestCase):
    def setUp(self):
        self.a = np.array([[0., 0., 0.], [3., 0., 0.], [2., 2., 0.], [0., 1., 0.]])
        self.f = np.array([[0, 1, 2], [0, 2, 3]])
        self.b = self.a + np.array([.3, -.1, 1.4])
        self.d = np.tile([0., 0., 1.], (4, 1))
        self.data = geometry.local(self.a, self.f, self.b, self.d)

    def test_replay_with_rotation_and_scale(self):
        rot = np.array([[0., 1., 0.], [0., 0., 1.], [1., 0., 0.]])
        moved = 2*self.a@rot+3
        replay = geometry.restore(moved, self.f, self.data)
        np.testing.assert_allclose(replay['b'], 2*self.b@rot+3)
        np.testing.assert_allclose(replay['direction'], self.d@rot)

    def test_foreign_frames_and_invalid_directions(self):
        with self.assertRaises(ValueError):
            recipe.vectors(dict(self.data, triangles=[0, 1, 0, 1]), self.f, 4)
        with self.assertRaises(ValueError):
            recipe.vectors(dict(self.data, direction=2*self.d), self.f, 4)

    def test_local_edit_and_undo(self):
        h = dict(index=0, radius=1, delta=[0, 0, .5])
        edited = geometry.handles(self.a, self.f, self.b, [h])
        np.testing.assert_allclose(edited[0], self.b[0]+[0, 0, .5])
        np.testing.assert_array_equal(edited[1:], self.b[1:])
        np.testing.assert_array_equal(self.b, geometry.handles(self.a, self.f, self.b, []))

    def test_neutral_customization(self):
        neutral = np.array([.1, 7., 16., .1])
        state = dict(station=np.linspace(0., 1., 4), neutral=neutral.copy())
        np.testing.assert_allclose(inflation.customize(state, dict(gain=1.2)), neutral*1.2)
        self.assertFalse(np.array_equal(neutral, inflation.customize(state, dict(full=.1))))
        np.testing.assert_array_equal(inflation.customize(state, {}), neutral)


def run_step(op, previous=None, body=None, **params):
    data = dict(op=op, token=previous['token'] if previous else '', params=params)
    encoded = json.dumps(data).encode()
    headers = {'Origin': URL, 'Content-Type': 'application/json'}
    if body is not None:
        headers['X-Study'] = base64.b64encode(encoded).decode()
    request = Request(URL+'/step', body or encoded, headers)
    with urlopen(request, timeout=180) as response:
        return json.load(response)


def reconstruct():
    src = run_step('source', id='FMA34682')
    pose = run_step('place', src, part=0, layer=2, mode='atlas')
    outline = run_step('outline', pose, level='Balanced')
    outline = run_step('outline', outline, level='Balanced', marks=[])
    base = run_step('base', outline, region=0, smooth=1, handles=[])
    bank = run_step('score', base, smooth=1, handles=[], reduce=True)
    return run_step('customize', bank, preset=bank['bank']['winner'], rim=.1, detail=0, fair=.5)


@unittest.skipUnless(URL, 'Set VCP_STUDIO_URL to run against a running studio')
class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.neutral = reconstruct()
        cls.accepted = run_step('audit', cls.neutral, gain=1)
        cls.data = cls.accepted['recipe']

    def test_accepted_reopens_without_source(self):
        self.assertEqual(self.accepted['audit']['final'], 'pass')
        self.assertTrue(self.accepted['audit']['bones'])
        self.assertEqual(self.accepted['stage'], 7)
        back = run_step('restore', body=json.dumps(self.data).encode())
        self.assertNotIn('reference', back['meshes'])
        self.assertEqual(back['meshes']['surface'], self.accepted['meshes']['surface'])
        updated = run_step('audit', back, gain=1.1)
        self.assertEqual(updated['recipe']['neutral'], self.data['neutral'])
        self.assertNotEqual(updated['meshes']['surface'], back['meshes']['surface'])

    def test_live_matches_evaluated_top(self):
        live = run_step('live', self.neutral, full=.1)['vertices']
        updated = run_step('tune', self.neutral, full=.1)
        vertices = base64.b64decode(updated['meshes']['surface']['v'])
        self.assertEqual(vertices[len(vertices)//2:], base64.b64decode(live))

    def test_rejections_preserve_draft(self):
        changed = dict(self.data, guide='foreign')
        with self.assertRaises(HTTPError) as mismatch:
            run_step('restore', body=json.dumps(changed).encode())
        self.assertEqual(mismatch.exception.code, 422)
        with self.assertRaises(HTTPError):
            run_step('score', self.neutral)
        with self.assertRaises(HTTPError):
            run_step('tune', self.neutral, gain=-1)
        same = run_step('tune', self.neutral)
        self.assertEqual(same['meshes']['surface'], self.neutral['meshes']['surface'])


if __name__ == '__main__':
    unittest.main()
