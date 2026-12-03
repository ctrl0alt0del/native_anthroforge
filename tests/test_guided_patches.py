import numpy as np
import pytest

from anthroforge.core.entities import IDENTITY
from anthroforge.native import guided_patches, guided_paths, triangle_material
from tests.test_guided_paths import landmarks, surface


def loop(mesh, positions):
    from dataclasses import replace

    curve = replace(landmarks(*positions), closed=True)
    path, faces = guided_paths.evaluate(mesh, IDENTITY, curve)
    return path.array()[:, :3], faces


def square(mesh, lo, hi):
    return loop(mesh, [(lo, lo+.01, 0), (hi, lo+.01, 0), (hi, hi, 0), (lo, hi, 0)])


def test_clipped_patch_preserves_material_across_faces_and_holes(session):
    guide = surface(session.engine)
    loops = [square(guide, .1, .9), square(guide, .3, .6)]
    clipped = guided_patches.clip(guide, loops, 0, [.7, .2, 0])
    origins, weights = triangle_material.arrays(clipped)
    source = guide.array(0)[guide.array(3)[origins[1:]]]
    expected = np.einsum("fij,fjk->fik", weights.reshape(-1,3,3), source)
    actual = clipped.array(0)[clipped.array(3)]
    np.testing.assert_allclose(actual, expected, atol=1e-12)
    area = np.linalg.norm(np.cross(actual[:,1]-actual[:,0], actual[:,2]-actual[:,0]), axis=1)
    assert area.sum()/2 == pytest.approx(.8*.79-.3*.29)


def test_rejects_interior_witness_on_boundary(session):
    guide = surface(session.engine)
    with pytest.raises(ValueError, match="away from its boundary"):
        guided_patches.clip(guide, [square(guide, .1, .9)], 0, [.5, .11, 0])
