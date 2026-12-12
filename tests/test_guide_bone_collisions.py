"""Report endpoint overlap separately from the solver failure."""

from types import SimpleNamespace

import numpy as np

from anthroforge.application import guide_bone_collisions as collisions
from anthroforge.application.guide_contact_surfaces import Surfaces

CUBE = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float) * 0.02
FACES = np.array([
    [0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1],
    [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3],
])


def surfaces(offsets):
    """Raw and minimum-thickness surfaces per cube, as the facade packs them."""
    meshes = [(CUBE + offset, FACES) for offset in offsets for _ in range(2)]
    ranges = np.cumsum([(0, 0), *((len(p), len(f)) for p, f in meshes)], axis=0)
    return Surfaces(np.concatenate([p for p, _ in meshes]), np.concatenate([f for _, f in meshes]),
                    ranges)


def request(*names):
    rows = [SimpleNamespace(identity=SimpleNamespace(owner=n, instance="")) for n in names]
    entities = {n: SimpleNamespace(name=n.title()) for n in names}
    return SimpleNamespace(capture=SimpleNamespace(sources=rows),
                           document=SimpleNamespace(entity=entities.__getitem__))


def test_bones_driven_into_each_other_are_named_with_the_added_overlap():
    rest = surfaces([(0, 0, 0), (0.03, 0, 0), (0.2, 0, 0)])
    end = surfaces([(0, 0, 0), (0.01, 0, 0), (0.2, 0, 0)]).points
    found = collisions.collisions(rest, end)
    assert [(a, b) for _, a, b in found] == [(0, 1)]
    assert np.isclose(found[0][0], 0.01 * 0.02 * 0.02, rtol=1e-4)
    error = collisions.rejection(request("a", "b", "c"), rest, end, ValueError("did not converge"))
    assert str(error).startswith("did not converge. Bone overlap also increased")
    assert "A and B 4.0 cm³" in str(error) and "C" not in str(error).split("(")[1]


def test_an_overlap_present_at_capture_is_not_reported():
    rest = surfaces([(0, 0, 0), (0.01, 0, 0)])
    end = surfaces([(0, 0, 0), (0.01, 0, 0.001)]).points
    assert not collisions.collisions(rest, end)
    error = collisions.rejection(request("a", "b"), rest, end, ValueError("did not converge"))
    assert str(error).startswith("did not converge; no new bone collision")
