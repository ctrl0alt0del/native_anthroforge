"""Static profile contracts and the paired-shell extension on a real Direct Membrane."""

from dataclasses import replace
from math import radians

import numpy as np
import pytest

from anthroforge.application import membrane_geometry, property_catalog, storage
from anthroforge.core.tissue_settings import TissueInflation
from anthroforge.native import membrane_profiles as profiles
from tests.test_membrane_inflation_workflow import arrow, verify_preview
from tests.test_membrane_inflation_workflow import strip as strip
from tests.test_membrane_laws import grid


@pytest.mark.parametrize("name,value", [
    ("spoke_tilt", radians(90)), ("spoke_tilt", np.nan), ("spoke_split", -.001),
    ("spoke_split", 1.01), ("lobe_spacing", .51), ("lobe_spacing", -1),
    ("lobe_balance", np.inf), ("lobe_balance", 0),
])
def test_invalid_profile_values(name, value):
    with pytest.raises(ValueError):
        replace(TissueInflation(), **{name: value})


def test_lobes_follow_the_two_gaussian_level_section():
    u = np.linspace(0., 1., 2049)
    density = np.exp(-3.25 * ((u - .28) / .28)**2)
    density += .8 * np.exp(-3.25 * ((u - .72) / .28)**2)
    level = np.log(density / np.interp(u, [0., 1.], density[[0, -1]]))
    actual = profiles.lobe_profile(u, .44, .8)
    np.testing.assert_allclose(actual**2, np.maximum(level, 0) / level.max(), atol=1e-7)
    assert actual[0] == actual[-1] == 0
    assert actual[575] > actual[1473] > actual[1024]
    np.testing.assert_allclose(actual, profiles.lobe_profile(1-u, .44, 1.25), atol=1e-7)


def test_lobe_normalization_is_independent_of_mesh_sampling():
    u = np.linspace(0, 1, 129)
    for spacing in (0., .32, .5):
        for balance in (.1, 1., 2.):
            full = profiles.lobe_profile(u, spacing, balance)
            sparse = profiles.lobe_profile(u[::8], spacing, balance)
            assert np.all((0 <= full) & (full <= 1))
            np.testing.assert_allclose(full[::8], sparse)
    assert profiles.lobe_profile(u, 0., 1.)[64] == pytest.approx(1)


def test_automatic_frame_follows_the_outline_under_reflection():
    xyz, faces = grid()
    mirror = np.array([-1., 1., 1.])
    ring = xyz[[0, 30, 34, 4]]
    normals = np.tile([0., 0., 1.], (len(xyz), 1))
    axis = profiles.principal_axis(xyz, faces, ring)
    reflected = profiles.principal_axis(xyz * mirror, faces, ring * mirror)
    np.testing.assert_allclose(axis, [1., 0., 0.], atol=1e-12)
    np.testing.assert_allclose(reflected, axis * mirror, atol=1e-12)
    across = profiles.transverse(normals, axis, ring)
    other = profiles.transverse(normals * mirror, reflected, ring * mirror)
    np.testing.assert_allclose(other, across * mirror, atol=1e-12)


def test_tied_axes_and_rejected_degenerate_input():
    xyz, faces = grid()
    xyz[:, 0] *= 2 / 3
    axis = profiles.principal_axis(xyz, faces, xyz[[0, 30, 34, 4]])
    np.testing.assert_allclose(axis, np.array([1., 1., 0.]) / np.sqrt(2), atol=1e-10)
    with pytest.raises(ValueError, match="length axis"):
        profiles.stations(xyz, np.zeros(3))
    with pytest.raises(ValueError, match="nondegenerate"):
        profiles.principal_axis(xyz * 0, faces, xyz)


def offsets(session, target):
    session.wait()
    tissue = session.document.object(target)
    assert tissue.final_result.status == "ready", tissue.final_result.error
    base = session.assets[tissue.base_result.asset].mesh
    rest = session.assets[tissue.rest_result.asset].mesh
    points = rest.array(0).reshape(2, -1, 3)
    assert points.shape[1] == base.counts[0]
    return points - base.array(0), membrane_geometry.normals(base)


def test_spokes_are_paired_even_without_arrows_or_a_second_side(session, strip):
    _, target = strip
    verify_preview(session, target, dict(mode="MEDIAL_SPOKES", minimum=.001))
    (front, back), normals = offsets(session, target)
    vector = front - back
    depth = np.sum(vector * normals, axis=1)
    assert depth.min() == pytest.approx(.001)
    assert .019 < depth.max() <= .020001
    np.testing.assert_allclose(front, .62 * vector, atol=1e-10)
    np.testing.assert_allclose(back, -.38 * vector, atol=1e-10)
    np.testing.assert_allclose(np.linalg.norm(vector, axis=1), depth / np.cos(radians(23)))
    settings = session.document.object(target).parts[0].a.inflation
    assert property_catalog.dimension(settings, "spoke_tilt") == "ANGLE"


def test_spoke_split_endpoints_tilt_and_undo(session, strip):
    _, target = strip
    changes = dict(mode="MEDIAL_SPOKES", spoke_tilt=radians(31), spoke_split=0.)
    session.command("tissue.inflation", target=target, changes=changes)
    (front, back), _ = offsets(session, target)
    assert np.allclose(back, 0) and np.any(front)
    session.command("tissue.inflation", target=target, changes=dict(spoke_split=1.))
    (upper, lower), _ = offsets(session, target)
    np.testing.assert_allclose(upper, 0)
    np.testing.assert_allclose(lower, -front, atol=1e-10)
    session.command("undo")
    np.testing.assert_allclose(offsets(session, target)[0], [front, back], atol=1e-10)


def test_mixed_sides_keep_independent_amounts_and_storage(session, strip, tmp_path):
    _, target = strip
    verify_preview(session, target, dict(mode="IMPLICIT_LOBES", lobe_spacing=.46, lobe_balance=.5))
    (a, _), _ = offsets(session, target)
    session.command("tissue.configure", target=target, changes=dict(both_sides=True))
    changes = dict(mode="MEDIAL_SPOKES", spoke_tilt=radians(-32), spoke_split=.25)
    session.command("tissue.inflation", target=target, side="b", changes=changes)
    (front, back), _ = offsets(session, target)
    np.testing.assert_allclose(front - a, -back / 3, atol=1e-10)
    path = tmp_path / "mixed.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    doc, _ = storage.read_package(path, session.engine)
    item = doc.object(target)
    assert item.parts == item.final_material.parts == session.document.object(target).parts


def test_reversing_arrow_changes_lean_without_changing_normal_height(session, strip):
    key, target = strip
    arrow(session, key)
    ident = session.document.object(key).arrows[0].id
    session.command("tissue.inflation", target=target, changes=dict(mode="MEDIAL_SPOKES"))
    (before, _), normal = offsets(session, target)
    session.command("membrane.direction", target=key, action="reverse", arrow=ident)
    (after, _), _ = offsets(session, target)
    assert not np.allclose(before, after)
    projected = np.sum(before * normal, axis=1, keepdims=True) * normal
    np.testing.assert_allclose(before + after, 2 * projected, atol=1e-9)


def test_lobe_edits_change_only_the_active_panel(session, strip):
    _, target = strip
    session.command("tissue.inflation", target=target, changes=dict(mode="IMPLICIT_LOBES"))
    first, _ = offsets(session, target)
    session.command("tissue.inflation", target=target, changes=dict(lobe_spacing=.25))
    second, _ = offsets(session, target)
    assert np.max(abs(first - second)) > .001
    session.command("tissue.inflation", target=target, changes=dict(lobe_balance=1.6))
    third, _ = offsets(session, target)
    assert not np.allclose(third, second)
    np.testing.assert_array_equal(third[1], 0)
