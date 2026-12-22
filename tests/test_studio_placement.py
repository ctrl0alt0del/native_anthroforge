"""Studio and ordinary Tissue share the same material and history path."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import guide_displacement_pose, membrane_geometry, storage
from anthroforge.application import membrane_elevation as elevation
from tests.test_membrane_inflation_workflow import strip as strip_fixture

strip = strip_fixture


def test_frame_rotation_scale_and_wrong_material():
    a = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    f = np.array([[0, 1, 2]])
    delta = np.array([[0., 0., 0.], [0., 0., .005], [.002, 0., .015]])
    field = elevation.encode("a", a, f, delta)
    moved = 1.2 * np.roll(a, 1, axis=1) + 7
    result, _ = elevation.resolve("a", moved, f, field)
    np.testing.assert_allclose(result - moved, np.roll(delta, 1, axis=1)*1.2, atol=1e-14)
    with pytest.raises(ValueError, match="Rebind"):
        elevation.resolve("b", moved, f, field)
    with pytest.raises(ValueError, match="finite"):
        replace(field, delta=((0., np.nan, 0.),)*3)


def mesh(session, target, phase="base"):
    result = getattr(session.document.object(target), phase+"_result")
    assert result.status == "ready", (result, session.scheduler.errors)
    return session.assets[result.asset].mesh


def edit(session, target, name, **kwargs):
    session.command("tissue."+name, target=target, **kwargs)
    session.wait()
    return mesh(session, target, "rest").array(0).copy()


def test_reuse_requires_matching_placement_and_unedited_footprint(session, strip):
    key, target = strip
    offsets = np.tile([0., 0., 2.], (mesh(session, target).counts[0], 1))
    edit(session, target, "placement", vectors=offsets.tolist())
    doc = session.document
    source = doc.object(key)
    retained = membrane_geometry.retained_patch(doc, session.resources, source, 0)
    assert retained is not None
    current = session.assets[source.result.asset].mesh
    np.testing.assert_array_equal(retained.array(3), current.array(3))
    changed = replace(source, construction_revision=source.construction_revision + 1)
    assert membrane_geometry.retained_patch(doc, session.resources, changed, 0) is None


def test_displacement_generation_requires_ordered_correspondence(session, strip):
    from types import SimpleNamespace as Row
    _, target = strip
    base = mesh(session, target)
    resources = Row(meshes={"old": Row(mesh=base)})
    stage = Row(asset="old", construction_generation="x")
    step = Row(id="x", stage=stage, predecessor="p", sources=("a",))
    args = resources, Row(id="p"), step, [Row(key="a")]
    assert guide_displacement_pose.same_material(*args, base)
    swapped = Row(array=lambda i: base.array(i)[::-1], counts=base.counts)
    assert not guide_displacement_pose.same_material(*args, swapped)
    assert not guide_displacement_pose.same_material(*args[:3], [Row(key="b")], base)


def test_local_placement_and_reopen(session, strip, tmp_path):
    _, target = strip
    old = mesh(session, target).array(0).copy()
    vectors = np.tile([2., 1., 3.], (len(old), 1))
    rest = edit(session, target, "placement", vectors=vectors.tolist())
    placed = mesh(session, target).array(0).copy()
    np.testing.assert_allclose(placed, old + vectors/1000, atol=1e-8)
    np.testing.assert_allclose(rest[len(old):], placed)
    changed = edit(session, target, "morphology", changes={"gain": 1.25})
    np.testing.assert_allclose(changed[len(old):], placed)
    np.testing.assert_allclose(changed[:len(old)] - placed, (rest[:len(old)] - placed)*1.25)
    verify_reopen(session, target, tmp_path)


def verify_reopen(session, target, tmp_path):
    file = tmp_path / "placed.anthroforgex"
    session.command("save", path=str(file), blocked_policy="wait")
    doc, _ = storage.read_package(file, session.engine)
    old = session.document.object(target)
    assert doc.object(target).placement == old.placement
    assert doc.object(target).morphology == old.morphology
    assert doc.object(target).rest_material.placement == old.placement
    session.command("undo")
    assert session.document.object(target).morphology.gain == 1


def test_neutral_profile_and_signed_bands(session, strip, tmp_path):
    _, target = strip
    xyz = mesh(session, target).array(0).copy()
    u = ((xyz[:, 0] - xyz[:, 0].min()) / np.ptp(xyz[:, 0])).tolist()
    rest = edit(session, target, "neutral", thickness_mm=[10.]*len(u), station=u)
    band = dict(center=.5, width=.1, strength=-.6)
    result = edit(session, target, "morphology", changes={"bands": [band]})
    np.testing.assert_allclose(np.linalg.norm(rest[:len(u)]-xyz, axis=1), .01)
    assert np.linalg.norm(result[:len(u)]-xyz, axis=1).min() < .006
    verify_reopen(session, target, tmp_path)
