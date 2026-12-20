"""Verify interval arithmetic and the connection between scored and displayed presets."""
import sys
import unittest
from pathlib import Path

import numpy as np
from part_exports import records
from preset_bank import FLOOR_MM, Sheet, baseline, settings, trial_points
from ray_compare import intervals, lengths, policies
from ray_inputs import load, placements


class IntervalChecks(unittest.TestCase):
    def test_gap_and_missing_ray(self):
        rays = [[0., .125, 15., 18.], [-2., 3.], []]
        fit = dict(measured=np.array([True, True, False]), counts=np.array([4, 2, 0]),
                   thickness=np.array([18., 5., .1]))
        variants = dict(policies(fit, intervals(fit, rays)))
        np.testing.assert_allclose(variants['occupied']['thickness'], [3.125, 5., .1])
        np.testing.assert_allclose(variants['longest']['thickness'], [3., 5., .1])
        np.testing.assert_array_equal(variants['single']['measured'], [False, True, False])
        np.testing.assert_allclose(fit['thickness'], [18., 5., .1])

    def test_bad_hit_lists(self):
        for hits in ([], [2], [2, 1], [0, np.nan]):
            with self.assertRaises(ValueError):
                lengths(hits)


def verify_height(sheet, height, row):
    mode = row['model']
    x = dict(trial_points(mode, 32))[int(row['index'])]
    factor = baseline(sheet, settings(mode, x, sheet.radius))
    expected = FLOOR_MM + float(row['depth_mm'])*factor
    np.testing.assert_allclose(height, expected, atol=5.1e-7, rtol=0)


def verify(root):
    output = root/'ray-comparison'
    scores = records(output/'ray-scores.csv')
    count = 0
    for key, _ in placements(root, output):
        fit, _ = load(root, output, key)
        sheet = Sheet(fit)
        with np.load(output/(key+'-heights.npz')) as heights:
            for row in (s for s in scores if s['case'] == key):
                verify_height(sheet, heights[row['rule']], row)
                count += 1
    if not count or count != len(scores):
        raise ValueError('Unverified preset geometry')
    print('Verified preset heights', count)


if __name__ == '__main__':
    verify(Path(sys.argv.pop()))
    unittest.main()
