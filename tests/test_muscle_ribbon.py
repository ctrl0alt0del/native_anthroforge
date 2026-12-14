"""Surface support, visibility and the sealed gesture boundary for Muscle Paint."""
import numpy as np
import pytest

from anthroforge.application.muscle_paint import brush, patch, ribbon
from anthroforge.application.muscle_paint.geometry import length
from anthroforge.application.muscle_paint.model import Draft
from anthroforge.core.entities import IDENTITY


def folded(engine):
    profile = [(-1., 0.), (0., 0.), (.6, -.8)]
    xyz = np.array([(x, y, z) for y, z in profile for x in (-1., 1.)])
    faces = np.array([[0, 1, 2], [2, 1, 3], [2, 3, 4], [4, 3, 5]])
    vertices = np.vstack((xyz, xyz - [0, 0, .01]))
    indices = np.vstack((faces, faces + len(xyz))).ravel()
    return engine.create_mesh(vertices, indices, np.arange(0, len(indices)+1, 3))


def paint(mesh, points, preview=False, view=None):
    capture = brush.gesture(mesh, [points], "directional", .4, False, 0, view, 0, preview)
    draft = brush.edit(mesh, Draft("Fold", "root", "asset"), *capture, "directional", 0)
    return ribbon.attach(mesh, draft)


def area(patch):
    a, b, c = patch.points[patch.triangles].transpose(1, 0, 2)
    return length(np.cross(b-a, c-a)).sum() / 2


@pytest.mark.parametrize("preview", [True, False])
def test_width_and_clipping_on_coarse_ridge(session, preview):
    mesh = folded(session.engine)
    draft = paint(mesh, [(-.7, -.05, 0), (.7, -.05, 0)], preview)
    part, = draft.ribbon.parts
    surface = part.patch
    np.testing.assert_allclose(part.edges[:, 1, 1], .09, atol=1e-10)
    np.testing.assert_allclose(part.edges[:, 1, 2], -.12, atol=1e-10)
    assert area(surface) == pytest.approx(1.4 * .4)
    assert max(surface.parents) < 4
    source = mesh.array(0)[mesh.array(3)[surface.parents]]
    xyz = surface.barycentric @ source
    np.testing.assert_allclose(xyz, surface.points[surface.triangles], atol=1e-10)
    assert not surface.points.flags.writeable
    assert ribbon.for_fit(mesh, draft, 0) is draft.ribbon.parts


def test_local_and_complete_agree(session):
    mesh = folded(session.engine)
    part, = paint(mesh, [(-.7, -.05, 0), (.7, -.05, 0)]).ribbon.parts
    complete = patch.extract(mesh, part, 0, complete=True)
    np.testing.assert_array_equal(complete.parents, part.patch.parents)
    np.testing.assert_allclose(complete.points, part.patch.points, atol=1e-10)
    assert area(complete) == pytest.approx(area(part.patch))
    assert length(np.diff(complete.ends, axis=1)).sum() == pytest.approx(.8)
    assert length(np.diff(complete.outline, axis=1)).sum() == pytest.approx(2.8)


def test_narrow_break_cannot_bridge_disconnected_faces(session):
    vertices = [(x, y, 0) for x in (-1, -.003, .003, 1) for y in (-1, 1)]
    corners = [0, 2, 3, 0, 3, 1, 4, 6, 7, 4, 7, 5]
    mesh = session.engine.create_mesh(vertices, corners, [0, 3, 6, 9, 12])
    draft = paint(mesh, [(-.6, 0, 0), (.6, 0, 0)])
    first, second = draft.ribbon.parts
    assert first.sheet != second.sheet
    assert first.patch.points[:, 0].max() < second.patch.points[:, 0].min()
    with pytest.raises(ValueError, match="Connect stroke"):
        ribbon.for_fit(mesh, draft, 0)


def test_external_occlusion_breaks_stroke(session):
    mesh = folded(session.engine)
    points = [[x, y, .3] for x, y in [(-.12, -.5), (.12, -.5), (.12, .2), (-.12, .2)]]
    wall = session.engine.create_mesh(points, [0, 1, 2, 0, 2, 3], [0, 3, 6])
    view = dict(eye=[0, 0, 1], direction=[0, 0, -1], perspective=False,
                occluders=[(wall, IDENTITY)])
    draft = paint(mesh, [(-.7, -.05, 0), (.7, -.05, 0)], view=view)
    assert len(draft.strokes) == len(draft.ribbon.parts) == 2
    for part in draft.ribbon.parts:
        assert np.all(abs(part.patch.points[:, 0]) >= .12 - 1e-10)


@pytest.mark.parametrize("preview", [True, False])
@pytest.mark.parametrize("perspective", [True, False])
def test_sparse_drag_follows_visible_fold(session, preview, perspective):
    mesh = folded(session.engine)
    view = dict(eye=[0, 0, 2], direction=[0, 0, -1], perspective=perspective)
    endpoints = [(0, -.65, 0), (0, .48, -.64)]
    draft = paint(mesh, endpoints, preview, view)
    part, = draft.ribbon.parts
    assert not draft.ribbon.correction
    np.testing.assert_allclose(part.xyz[[0, -1]], endpoints, atol=1e-9)
    assert np.min(length(part.xyz)) < .1
    assert max(part.patch.parents) < 4


@pytest.mark.parametrize("back_depth", [None, .01, .6])
def test_sparse_drag_over_gap_keeps_only_the_two_front_runs(session, back_depth):
    vertices = [(x, y, 0) for x in (-1, -.2, .2, 1) for y in (-1, 1)]
    corners = [0, 2, 3, 0, 3, 1, 4, 6, 7, 4, 7, 5]
    if back_depth:
        vertices.extend((x, y, -back_depth) for x in (-1, 1) for y in (-1, 1))
        corners.extend([8, 10, 11, 8, 11, 9])
    mesh = session.engine.create_mesh(vertices, corners, np.arange(0, len(corners) + 1, 3))
    view = dict(eye=[0, 0, 2], direction=[0, 0, -1], perspective=False)
    draft = paint(mesh, [(-.7, 0, 0), (.7, 0, 0)], view=view)
    left, right = draft.ribbon.parts
    assert left.xyz[:, 0].max() <= -.2 and right.xyz[:, 0].min() >= .2
    assert draft.ribbon.correction.startswith("Connect stroke")


def test_steep_visible_ridge_is_not_a_depth_jump(session):
    profile = [(-.4, 0.), (0., 2.5), (.4, 0.)]
    vertices = [(x, y, z) for y, z in profile for x in (-1., 1.)]
    corners = [0, 1, 2, 2, 1, 3, 2, 3, 4, 4, 3, 5]
    mesh = session.engine.create_mesh(vertices, corners, [0, 3, 6, 9, 12])
    view = dict(eye=[0, 0, 5], direction=[0, 0, -1], perspective=False)
    draft = paint(mesh, [(0, -.4, 0), (0, .4, 0)], view=view)
    part, = draft.ribbon.parts
    assert max(part.xyz[:, 2]) > 2.45
    np.testing.assert_allclose(part.xyz[[0, -1], 1], [-.4, .4], atol=1e-9)


@pytest.mark.parametrize("preview", [True, False])
def test_miss_on_one_connected_sheet_separates_stroke(session, preview):
    vertices = [(x, y, 0) for x in (-1, -.2, .2, 1) for y in (-1, -.5, 1)]
    quads = [0, 1, 3, 6, 7]  # The two sides join below the pointer path.
    corners = [i + d for i in quads for d in (0, 3, 4, 0, 4, 1)]
    mesh = session.engine.create_mesh(vertices, corners, np.arange(0, len(corners) + 1, 3))
    view = dict(eye=[0, 0, 2], direction=[0, 0, -1], perspective=False)
    draft = paint(mesh, [(-.7, 0, 0), (.7, 0, 0)], preview, view)
    left, right = draft.ribbon.parts
    assert left.sheet == right.sheet
    assert left.patch.points[:, 0].max() <= -.2
    assert right.patch.points[:, 0].min() >= .2
