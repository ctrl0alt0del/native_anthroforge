"""A rotating contact needs fresh separation evidence throughout each SCP replay."""

from threading import Event

import numpy as np
import pytest

from anthroforge.native.kinetic import ContactRejection, Facade

FACES = np.arange(6, dtype=np.int32).reshape(2, 3)


@pytest.fixture(params=["cpu", "cuda"])
def facade(monkeypatch, request):
    monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", request.param)
    return Facade(3, FACES, 6, Event())


def sheets(kind, gap):
    if kind == "edge":
        a = [[-4, 0, 0], [4, 0, 0], [0, -2, 0]]
        b = [[0, -4, 0], [0, 4, 0], [2, 0, 0]]
    else:
        a = [[-4, -4, 0], [4, -4, 0], [0, 4, 0]]
        b = [[0, 0, 0], [0.5, 0, 0], [0, 0.5, 0]]
    points = np.array(a + b) * 0.001
    points[3:, 2] = gap
    return points


def turn(points, degrees):
    angle = np.deg2rad(degrees)
    c, s = np.cos(angle), np.sin(angle)
    return points @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


@pytest.mark.parametrize("kind", ["face", "edge"])
@pytest.mark.parametrize("guides", [3, 6])
@pytest.mark.parametrize("gap", [4e-11, 1e-5])
def test_rotating_pair_stays_separated(facade, kind, guides, gap):
    start = sheets(kind, gap)
    solver = Facade(guides, FACES, 6, facade.cancel)
    target = turn(start, 80)
    actual = target.copy()
    solver.step(start, actual)
    np.testing.assert_array_equal(actual, target)
    solver.step(start, target, verify=True)
    np.testing.assert_array_equal(solver.replay(start, target), target)


@pytest.mark.parametrize("kind", ["face", "edge"])
def test_repeated_mirrored_edits_do_not_reuse_a_previous_plane(facade, kind):
    start = sheets(kind, 1e-7) * [-1, 1, 1]
    for angle in (12, -80, 0, 12):
        target = turn(start, angle) + [0.12, -0.2, 0.3]
        np.testing.assert_array_equal(facade.replay(start, target), target)


@pytest.mark.parametrize("kind", ["face", "edge"])
def test_crossing_after_safe_rotation_is_not_skipped(facade, kind):
    start = sheets(kind, 1e-5)
    safe = turn(start, 65)
    target = turn(sheets(kind, -1e-5), 65)
    facade.step(start, safe, verify=True)
    with pytest.raises(ContactRejection, match="certify"):
        facade.step(start, target, verify=True)
    corrected = target.copy()
    facade.step(start, corrected)
    np.testing.assert_array_equal(corrected[3:], target[3:])
    assert not np.array_equal(corrected[:3], target[:3])
    facade.step(start, corrected, verify=True)


def test_coplanar_midstep_collapse_is_not_safe_even_with_separated_ends(facade):
    start = sheets("face", 1e-5)
    end = start * [-1, 1, -1]
    with pytest.raises(ContactRejection, match="certify"):
        facade.step(start, end, verify=True)


def test_subdivision_cannot_relax_the_endpoint_clearance(facade):
    start = sheets("face", 1e-5)
    target = turn(sheets("face", 1e-8), 30)
    actual = target.copy()
    facade.step(start, actual)
    assert not np.array_equal(actual, target)
    facade.step(start, actual, verify=True)


def test_topology_is_owned_with_its_edge_index(facade):
    faces = FACES.copy()
    solver = Facade(3, faces, 6, facade.cancel)
    faces[0] = [1, 2, 0]
    np.testing.assert_array_equal(solver.faces, FACES)
    assert not solver.faces.flags.writeable and not solver.edges.flags.writeable


@pytest.mark.parametrize("kind", ["edge", "face"])
def test_same_side_endpoints_can_cross_twice_during_deformation(facade, kind):
    start = sheets(kind, 1e-5)
    end = start.copy()
    end[3:, 0] += 0.001
    end[:, 2] -= end[:, 0]
    # At the shared feature the gap is 1e-5 - 0.001*t*(1-t).
    with pytest.raises(ContactRejection, match="certify"):
        facade.step(start, end, verify=True)
    np.testing.assert_array_equal(facade.replay(start, start), start)
    assert facade.stats.peak_pairs == facade.stats.retries == 0
    facade.cancel.set()
    with pytest.raises(ValueError, match="cancelled"):
        facade.replay(start, start)
