"""Bone mesh preparation: the closed-manifold check, assisted repair with its report, connected
pieces and quadric reduction to the working resolution."""

import numpy as np
import pytest

from anthroforge.native import bone_mesh
from anthroforge.native.mesh import GeometryEngine
from tests.test_native_skeleton import capsule


@pytest.fixture(scope="module")
def engine():
    return GeometryEngine()


def test_closed_capsule_passes_the_check(engine):
    report = bone_mesh.check(_mesh(engine, *capsule()))
    assert report.closed_manifold and report.pieces == 1 and report.volume > 0
    assert report.boundary_edges == report.nonmanifold_edges == report.orientation_conflicts == 0


def test_repair_reports_and_fixes_a_broken_soup(engine):
    vertices, triangles = capsule()
    report = bone_mesh.check(_mesh(engine, vertices, triangles))
    fixed, changes = bone_mesh.repair(_mesh(engine, *_broken(vertices, triangles)))
    assert changes.welded > 0 and changes.removed_degenerate == 1
    assert changes.removed_duplicates == 1 and changes.flipped == 30
    assert changes.holes_filled == 3 and changes.holes_left == 0 and changes.largest_hole == 3
    assert changes.pieces == 1 and changes.closed_manifold
    assert changes.volume == pytest.approx(report.volume, rel=0.01)
    assert bone_mesh.check(fixed) == bone_mesh.check(fixed)  # The result is stable to re-check.
    assert bone_mesh.check(fixed).closed_manifold


def test_pieces_split_largest_first_and_select_one(engine):
    vertices, triangles = capsule()
    small = vertices * 0.5 + (20.0, 0.0, 0.0)
    pair = np.vstack([triangles, triangles + len(vertices)])
    both = _mesh(engine, np.vstack([vertices, small]), pair)
    labels = bone_mesh.pieces(both)
    assert labels[: len(triangles)].tolist() == [0] * len(triangles)
    assert set(labels[len(triangles) :].tolist()) == {1}
    assert not bone_mesh.check(both).closed_manifold
    assert bone_mesh.check(bone_mesh.piece(both, 0)).closed_manifold
    with pytest.raises(ValueError, match="out of range"):
        bone_mesh.piece(both, 2)


def test_large_holes_and_nonmanifold_edges_are_reported_not_hidden(engine):
    vertices, triangles = capsule()
    _, changes = bone_mesh.repair(
        _mesh(engine, vertices, triangles[2:]), bone_mesh.RepairSettings(hole=0.0)
    )
    assert changes.holes_left == 1 and changes.boundary_edges > 0 and not changes.closed_manifold
    fin = np.array([[triangles[0][0], triangles[0][1], len(vertices)]])
    extra = _mesh(engine, np.vstack([vertices, [[5.0, 5.0, 5.0]]]), np.vstack([triangles, fin]))
    report = bone_mesh.check(extra)
    assert report.nonmanifold_edges == 1 and not report.closed_manifold
    with pytest.raises(ValueError, match="repair settings"):
        bone_mesh.repair(extra, bone_mesh.RepairSettings(weld=0.0))


def test_reduction_keeps_a_closed_manifold_and_its_volume(engine):
    mesh = _mesh(engine, *capsule())
    before = bone_mesh.check(mesh)
    reduced, report = bone_mesh.reduce(mesh, 400)
    assert reduced.counts[3] <= 420 and report.closed_manifold
    assert report.volume == pytest.approx(before.volume, rel=0.02)
    same, _ = bone_mesh.reduce(mesh, 10**6)
    assert same.counts[3] == mesh.counts[3]


def _mesh(engine, vertices, triangles):
    triangles = np.asarray(triangles, np.int64)
    offsets = np.arange(0, 3 * len(triangles) + 1, 3)
    return engine.create_mesh(vertices, triangles.reshape(-1), offsets)


def _broken(vertices, triangles):
    """A triangle soup with three separate missing triangles, 30 flipped faces, a duplicate face
    and a sliver that collapses when welded."""
    soup = vertices[triangles].reshape(-1, 3)
    faces = np.arange(len(soup)).reshape(-1, 3)
    faces = faces[np.r_[0:5, 7:20, 21 : len(faces)]].copy()
    faces[30:60] = faces[30:60, ::-1]
    soup = np.vstack([soup, soup[0] + 1e-9])
    faces = np.vstack([faces, faces[100:101], [[0, len(soup) - 1, 1]]])
    return soup, faces


def test_percentage_rounding_preserves_the_vertex_floor(engine):
    mesh = _mesh(engine, *capsule(22, 27))
    assert mesh.counts[3] == 1188
    working, _ = bone_mesh.reduce(mesh)
    surface, _ = bone_mesh.surface(mesh)
    assert working.counts[0] == surface.counts[0] == 300
