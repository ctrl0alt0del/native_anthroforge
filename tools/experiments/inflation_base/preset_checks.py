"""Focused controls for the experimental construction search. Run explicitly."""
import unittest

import numpy as np
from preset_bank import FLOOR_MM, Score, bank, best, trial_points
from preset_detail import pack, reconstructed, unpack


def strip():
    grid = np.mgrid[0:9, 0:5].reshape(2, -1).T
    a = np.column_stack((grid, np.zeros(len(grid))))*4.
    i = np.arange(45).reshape(9, 5)[:-1, :-1].ravel()
    f = np.vstack((np.c_[i, i+5, i+6], np.c_[i, i+6, i+1]))
    return dict(a=a, b=a.copy(), f=f, measured=np.ones(45, bool), thickness=np.ones(45))


class Checks(unittest.TestCase):
    def test_bank_recovers_known_shape_and_reference_depth(self):
        fit = strip()
        x = dict(trial_points('BETA', 8))[3]
        initial = Score(fit).evaluate('BETA', 3, x)
        fit['thickness'] = FLOOR_MM+5.*(initial.height-FLOOR_MM)
        candidate = best(bank(Score(fit), 8)[0])
        self.assertEqual((candidate.mode, candidate.index), ('BETA', 3))
        np.testing.assert_allclose(candidate.height, fit['thickness'], atol=1.e-12)

    def test_missing_measurement_cannot_affect_selection(self):
        fit = strip()
        fit['measured'][13] = False
        first = best(bank(Score(fit), 8)[0])
        fit['thickness'][13] = 400.
        second = best(bank(Score(fit), 8)[0])
        np.testing.assert_array_equal(first.height, second.height)

    def test_empty_mask_rejected(self):
        fit = strip()
        fit['measured'][:] = False
        with self.assertRaisesRegex(ValueError, 'measured support'):
            Score(fit)

    def test_discrete_depth_is_best_of_twelve_amplitudes(self):
        score = Score(strip())
        candidate = score.evaluate('EDGE_BAND', 0, None, True)
        signal = candidate.height-FLOOR_MM
        step = signal*score.reference/np.linalg.norm(signal*score.norm)
        errors = [np.linalg.norm(score.norm*(step*i/10-score.target)) for i in range(1, 13)]
        self.assertAlmostEqual(candidate.rmse, min(errors))

    def test_bytes_preserve_constant_and_bounded_signed_correction(self):
        h = np.linspace(.05, 25., 50)
        baseline = 12.+np.cos(h)
        np.testing.assert_array_equal(unpack(*pack(np.full(10, -1.))), -np.ones(10))
        restored = reconstructed(h, baseline)
        self.assertLessEqual(np.max(abs(restored-h)), np.ptp(h-baseline)/510+1.e-12)
        self.assertGreaterEqual(restored.min(), h.min())


if __name__ == '__main__':
    unittest.main()
