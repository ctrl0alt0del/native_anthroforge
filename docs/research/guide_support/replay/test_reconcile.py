"""Numerical checks for the support design. Run directly, no application or project writes."""

import unittest

import geometry as geo
import numpy as np
import reconcile as rec
from body import Index
from geometry import Review
from numpy.testing import assert_allclose, assert_array_equal
from recapture import require_clear, resolve, resolve_deformed
from transforms import Affine, mapping

Z = np.array([0., 0., 1.])
X = np.array([1., 0., 0.])
Y = np.array([0., 1., 0.])
BASE = np.array([[-3., -3., 0.], [3., -3., 0.], [3., 3., 0.], [-3., 3., 0.], [0., 0., 0.]])
FACES = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
SIDES = np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]])
TETRA = np.array([[0., 0., 0.], [4., 0., 0.], [0., 4., 0.], [0., 0., 4.]])


def move(z):
    return rec.Field(np.array([4]), np.array([z * Z]))


def stamp(parents=(), ids=(1,), revision=(1,), params=(1,)):
    return rec.Stamp(parents, ids, revision, params)


class ShapeTests(unittest.TestCase):
    def test_hard_part_parent_frame(self):
        origin = np.array([10., 20., 30.])
        axes = np.array([origin, origin + Y, origin - X])
        point = geo.solid(np.array([2., 1., 3.]), axes)
        assert_allclose(point, [9., 22., 33.])
        with self.assertRaises(Review):
            geo.solid(X, np.array([X, 2*X, 3*X]))

    def test_disc_evaluates_both_parents(self):
        lower = np.array([X, Y, -X, -Y]) * 10
        upper = lower + 4*Z + 2*X
        v = np.array([0., 0.5, 1.])[:, None, None]
        q = geo.spacer(lower, upper, v, 1.)
        assert_allclose(q[0], lower)
        assert_allclose(q[2], upper)
        assert_allclose(q[1, 0], [12., 0., 2.])
        with self.assertRaises(Review):
            geo.spacer(lower, lower, v, 1.)

    def test_span_to_checkpoint_to_dependent(self):
        left = np.array([-3*X, X*0, 3*X]) - 3*Y
        right = left + 6*Y + 2*Z
        v = np.array([0., 0.5, 1.])[:, None, None]
        q = geo.span(left, right, v, 2., Z)
        assert_allclose(q[1, 1], [0., -2/np.sqrt(10), 1+6/np.sqrt(10)])
        row = rec.Field(np.array([4]), q[1, 1:2] - BASE[4])
        lower = rec.propose(BASE, rec.normals(BASE, FACES), [row])
        rec.screen(BASE, FACES, lower)
        n = rec.normals(lower, FACES)
        height = geo.belly(np.array([[.5, 0.]]), 4., (2., 2.), np.zeros(1))
        upper = rec.propose(lower, n, [rec.height_field(row.rows, n, height)])
        assert_allclose(upper[4], q[1, 1] + 4*n[4])
        rec.screen(lower, FACES, upper)

    def test_span_rejects_reversed_rails(self):
        left = np.array([X, 2*X])
        with self.assertRaises(Review):
            geo.span(left, left - Y, .5, 1., Z)

    def test_belly_and_pad_material_coordinates(self):
        uv = np.array([[0., 0.], [.5, 0.], [1., 0.], [.5, 1.]])
        h = geo.belly(uv, 12., (2., 2.), np.array([0., -.25, 0., .5]))
        assert_allclose(h, [0., 9., 0., 0.])
        assert_allclose(geo.pad(uv, [0., 0.], [1., 1.], 8.), [8., 4.5, 0., 0.])

    def test_swept_section_bends_with_waypoints(self):
        curve = np.array([X*0, X, X+Y])
        q = geo.sweep(curve, Z, np.ones((3, 2)), np.array([0., np.pi/2]))
        assert_allclose(q[:, 0], curve + Z)
        assert_allclose(q[-1, 1], curve[-1] + X, atol=1e-12)
        with self.assertRaises(Review):
            geo.sweep(np.array([X*0, X, X*0]), Z, np.ones((3, 2)), np.zeros(1))

    def test_cage_affine_precision_and_volume(self):
        ids = np.repeat(np.arange(4)[None], 4, axis=0)
        weights = .6*np.eye(4) + .1
        target = geo.closed_volume(geo.material(TETRA, ids, weights), SIDES)
        moved = TETRA * [2., 1., 1.] + X
        center = moved.mean(0)
        q = geo.chamber(moved, ids, weights, SIDES, center, target)
        self.assertAlmostEqual(geo.closed_volume(q, SIDES), target)
        assert_allclose(q.mean(0), center)
        with self.assertRaises(Review):
            geo.chamber(moved, ids, weights, SIDES[:, ::-1], center)

    def test_slip_clearance_and_tether(self):
        opposite = BASE + Z
        samples = np.array([[-.5, -2., 0.], [.5, -2., 0.]])
        gap = rec.sliding(samples, Z, opposite, FACES[:, ::-1], .9)
        assert_allclose(gap, [1., 1.])
        with self.assertRaises(Review):
            rec.sliding(samples, Z, opposite, FACES[:, ::-1], 1.1)
        with self.assertRaises(Review):
            geo.tether(X, 5*X, 1., 3.)

    def test_passage_gap_between_stations(self):
        samples = np.array([Z*2, 3*Z])
        self.assertAlmostEqual(rec.passage(samples, BASE, FACES, 1.), 1.5)
        with self.assertRaises(Review):
            rec.passage(np.array([-2*Z, 2*Z]), BASE, FACES, .1)


class ReconciliationTests(unittest.TestCase):
    def test_route_and_local_invalidation(self):
        old = dict(span=stamp(("a", "b")), neighbor=stamp(("b", "c")), top=stamp(("span",)))
        new = dict(old, span=stamp(("a", "b"), revision=(2,)))
        plan = rec.plan(list(old), old, new)
        self.assertEqual(plan["neighbor"], rec.Action.KEEP)
        self.assertEqual(plan["top"], rec.Action.FOLLOW)
        new["span"] = stamp(("a", "b"), ids=(4,))
        self.assertEqual(rec.plan(list(old), old, new)["top"], rec.Action.REBIND)
        new["span"] = stamp(("a", "d"))
        self.assertEqual(rec.plan(list(old), old, new)["top"], rec.Action.BUILD)
        with self.assertRaises(Review):
            rec.plan(["top", "span"], old, new)

    def test_peers_and_omission(self):
        n = rec.normals(BASE, FACES)
        out = rec.propose(BASE, n, [move(2), move(3)])
        assert_array_equal(out[4], 3*Z)
        assert_array_equal(BASE[4], 0*Z)
        assert_array_equal(rec.propose(BASE, n, []), BASE)
        next_stage = rec.propose(out, rec.normals(out, FACES), [move(2)])
        assert_array_equal(next_stage[4], 5*Z)
        assert_array_equal(rec.propose(BASE, n, [move(2)])[4], 2*Z)

    def test_candidate_lifecycle(self):
        out = BASE.copy()
        out[4] = 2*Z
        self.assertEqual(rec.finish(BASE, FACES, out, [], 4, 5), rec.Action.DISCARD)
        def guard(p):
            geo.tether(p[4], 0*Z, 0., 1.)
        with self.assertRaises(Review):
            rec.finish(BASE, FACES, out, [guard], 4, 4)
        out[4] = out[1]
        with self.assertRaises(Review):
            rec.finish(BASE, FACES, out, [], 4, 4)
        with self.assertRaises(Review):
            rec.propose(BASE, rec.normals(BASE, FACES), [move(-1)])

    def test_nonlocal_intersection(self):
        second = np.array([[-1., -1., 2.], [1., -1., 2.], [0., 1., 4.]])
        base = np.vstack((BASE, second))
        faces = np.vstack((FACES, [5, 6, 7]))
        out = base.copy()
        out[5:] -= 3*Z
        with self.assertRaisesRegex(Review, "Nonlocal"):
            rec.screen(base, faces, out)

    def test_occupancy_change_and_deformed_source(self):
        index = Index(TETRA, SIDES)
        p = np.array([[.5, .5, .5], [4.5, .5, .5]])
        n = np.array([Z, Z])
        old = require_clear(index.bind(p, n))
        a, b = mapping("slide", TETRA.mean(0), 4)
        route, fresh = resolve(index, old, p, n, a, b)
        self.assertEqual(route, "recast")
        assert_array_equal(old.rows, [0])
        assert_array_equal(fresh.rows, [1])
        moved = b.apply(TETRA)
        moved[3, 2] += 1.
        _, updated = resolve_deformed(p, n, moved, SIDES)
        assert_allclose(updated.resolve(p, moved).motion, [Z*.75], atol=1e-6)

    def test_invalid_transform_and_ambiguous_hits(self):
        with self.assertRaises(Review):
            Affine(np.zeros((3, 3)), 0*X).inverse_rays(BASE, BASE)
        with self.assertRaises(Review):
            require_clear((None, [0]))
        with self.assertRaises(Review):
            geo.material(TETRA, np.array([[1, 2, 3]]), np.array([[.2, .3, .1]]))

    def test_all_contacts_can_disappear(self):
        index = Index(TETRA, SIDES)
        guide = TETRA + 5 * X
        n = rec.normals(guide, SIDES)
        binding = require_clear(index.bind(guide, n))
        field = binding.resolve(guide, TETRA)
        self.assertEqual(field.motion.shape, (0, 3))
        assert_array_equal(rec.propose(guide, n, [field]), guide)


if __name__ == "__main__":
    unittest.main()
