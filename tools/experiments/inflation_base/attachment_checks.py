"""Run with the inflation lab dependencies. Uses synthetic triangles only."""

from dataclasses import replace
from unittest import TestCase, main, mock

import attachment_flow as flow
import numpy as np
from attachment_flow import Pair, Ring, prepare, transport


def grid(width=5, height=4):
    x, y = np.meshgrid(np.arange(width), np.arange(height))
    nodes = np.arange(x.size).reshape(x.shape)
    a = nodes[:-1, :-1].ravel()
    lower = np.column_stack((a, a + 1, a + width))
    upper = np.column_stack((a + width, a + 1, a + width + 1))
    v = np.column_stack((x.ravel(), y.ravel(), np.zeros(x.size)))
    return v, np.vstack((lower, upper)), nodes


def annulus(n=48):
    theta = np.arange(n) * 2 * np.pi / n
    points = np.column_stack((np.cos(theta), np.sin(theta), np.zeros(n)))
    rings = [points * r for r in np.linspace(1., 2., 6)]
    a = np.arange(n * (len(rings) - 1))
    b = a + 1 - (a % n == n - 1) * n
    f = np.vstack((np.column_stack((a, a+n, b)), np.column_stack((b, a+n, b+n))))
    return np.vstack(rings), f


class AttachmentChecks(TestCase):
    def setUp(self):
        self.v, self.f, self.grid = grid()
        self.rows = tuple(range(len(self.f)))
        self.left = tuple(self.grid[:, 0])
        self.right = tuple(self.grid[:, -1])
        self.pair = Pair('strip', self.rows, self.left, self.right)

    def evaluated(self, *groups, thickness=None):
        field = prepare(self.v, self.f, groups, thickness)
        return transport(field, self.v, self.f)

    def test_strip_and_reversal(self):
        forward = self.evaluated(self.pair)
        reverse = self.evaluated(replace(self.pair, origin=self.right, insertion=self.left))
        np.testing.assert_allclose(forward, np.tile([1, 0, 0], (len(self.f), 1)), atol=1e-12)
        np.testing.assert_allclose(reverse, -forward, atol=1e-12)

    def test_measured_straight_span(self):
        angle, reach = flow.straight_span(40., 20.)
        self.assertAlmostEqual(np.rad2deg(angle), 30.)
        self.assertAlmostEqual(reach, 20 * np.sqrt(3))
        self.assertEqual(flow.straight_span(20., 20.)[1], 0.)
        for length, gap in [(0., 0.), (19., 20.), (30., -1.), (np.nan, 10.)]:
            with self.assertRaises(ValueError):
                flow.straight_span(length, gap)

    def test_broad_to_short_end(self):
        fan = replace(self.pair, insertion=self.right[1:3])
        direction = self.evaluated(fan)
        y = self.v[self.f].mean(1)[:, 1]
        self.assertGreater(direction[y < 1, 1].mean(), 0)
        self.assertLess(direction[y > 2, 1].mean(), 0)

    def test_shared_tendon_and_gap(self):
        x = self.v[self.f].mean(1)[:, 0]
        tendon = tuple(self.grid[:, 2])
        a = Pair('first', tuple(np.flatnonzero(x < 2)), self.left, tendon)
        b = Pair('second', tuple(np.flatnonzero(x > 2)), self.right, tendon)
        full = self.evaluated(a, b)
        np.testing.assert_allclose(full[:, 0], np.sign(2 - x))
        np.testing.assert_allclose(full, self.evaluated(b, a))
        single = prepare(self.v, self.f, [a])
        np.testing.assert_array_equal(single.active, x < 2)
        self.assertTrue(all(single.owners[i] is None for i in b.faces))

    def test_thickness(self):
        h = 1 + self.v[:, 0] * self.v[:, 1]
        q = self.evaluated(self.pair, thickness=h)
        np.testing.assert_allclose(q, self.evaluated(self.pair, thickness=3*h), atol=1e-12)
        self.assertGreater(abs(q[:, 1]).max(), .01)
        for bad in (h[:-1], -h, h * 0, h * np.nan):
            with self.assertRaises(ValueError):
                self.evaluated(self.pair, thickness=bad)

    def test_repeated_bands(self):
        x = self.v[self.f].mean(1)[:, 0]
        bands = [tuple(self.grid[:, i]) for i in range(5)]
        groups = []
        for i in range(4):
            rows = tuple(np.flatnonzero(x.astype(int) == i))
            start, end = (i, i+1) if i % 2 == 0 else (i+1, i)
            groups.append(Pair(str(i), rows, bands[start], bands[end]))
        result = self.evaluated(*groups)
        np.testing.assert_allclose(result[:, 0], (-1.) ** x.astype(int))

    def test_missing_and_stationary_are_distinct(self):
        with self.assertRaisesRegex(ValueError, 'Missing'):
            prepare(self.v, self.f, iter(()))
        with mock.patch.object(flow, 'through', return_value=self.v[self.f[:, 0]]):
            field = prepare(self.v, self.f, [self.pair])
        self.assertFalse(field.active[0])
        self.assertEqual(field.owners[0], 'strip')
        self.assertFalse(field.coordinates.flags.writeable)

    def test_annulus_and_disk(self):
        v, f = annulus()
        field = prepare(v, f, [Ring('loop', tuple(range(len(f))))])
        tangents = transport(field, v, f)
        centers = v[f].mean(1)
        cosine = (tangents * centers).sum(1) / np.linalg.norm(centers, axis=1)
        self.assertTrue(field.active.all())
        self.assertLess(abs(cosine).max(), .04)
        with self.assertRaisesRegex(ValueError, 'annulus'):
            self.evaluated(Ring('loop', self.rows))

    def test_transport_without_construction(self):
        field = prepare(self.v, self.f, [self.pair])
        matrix = np.array([[0., 2., 1.], [2., 1., 0.], [0., 0., 1.]])
        with mock.patch.object(flow, 'spsolve', side_effect=AssertionError):
            t = transport(field, self.v @ matrix + 5, self.f)
            expected = matrix[0] / np.linalg.norm(matrix[0])
            np.testing.assert_allclose(t, np.tile(expected, (len(self.f),1)), atol=1e-12)
            np.testing.assert_allclose(transport(field, self.v, self.f)[:, 0], 1)

    def test_invalid_bindings(self):
        for arc in (self.right, self.left[:1], self.left[::2], (-1, 0), (0, 6)):
            with self.assertRaises(ValueError):
                self.evaluated(replace(self.pair, origin=arc))
        with self.assertRaisesRegex(ValueError, 'Overlapping compartments'):
            self.evaluated(self.pair, replace(self.pair, name='duplicate'))
        with self.assertRaisesRegex(ValueError, 'Disconnected'):
            self.evaluated(replace(self.pair, faces=(0, len(self.f)-1)))

    def test_stale_or_collapsed_panel(self):
        field = prepare(self.v, self.f, [self.pair])
        with self.assertRaisesRegex(ValueError, 'indexing'):
            transport(field, self.v, self.f[::-1])
        with self.assertRaisesRegex(ValueError, 'Degenerate'):
            transport(field, self.v * 0, self.f)


if __name__ == '__main__':
    main()
