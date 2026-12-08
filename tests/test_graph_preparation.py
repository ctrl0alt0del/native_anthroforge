"""Preparation stage: identifying the bone by named object, group or connected piece, then repair
and reduction in one operation (specification §4.1)."""

import numpy as np
import pytest

from anthroforge.application import graph_preparation as prep
from anthroforge.native.mesh import GeometryEngine
from tests.test_native_skeleton import capsule

CUBE = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float) * 4 + 30
QUADS = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4]])
QUADS = np.vstack([QUADS, [1, 5, 7, 3]])


@pytest.fixture(scope="module")
def engine():
    return GeometryEngine()


def test_named_objects_identify_the_bone(engine, tmp_path):
    vertices, triangles = capsule()
    parts = [("o", "Femur", vertices, triangles), ("o", "Box", CUBE, QUADS)]
    path = _obj(tmp_path / "pair.obj", parts)
    source = prep.import_source(engine, path, prep.ImportSettings())
    assert source.labels.kind == "object" and source.labels.names == ("Femur", "Box")
    assert prep.default_identity(source) == prep.SourceIdentity("object", "Femur")
    femur = prep.prepare(source, prep.SourceIdentity("object", "Femur"), target=200)
    box = prep.prepare(source, prep.SourceIdentity("object", "Box"))
    assert femur.ready and femur.pieces == 1 and femur.working.counts[3] <= 200
    assert box.ready and box.report.volume == pytest.approx(64.0)
    assert box.bone.counts[3] == 12  # Each quad face is selected whole.


def test_groups_identify_the_bone_without_objects(engine, tmp_path):
    vertices, triangles = capsule()
    parts = [("g", "left", vertices, triangles), ("g", "right", CUBE, QUADS)]
    path = _obj(tmp_path / "groups.obj", parts)
    source = prep.import_source(engine, path, prep.ImportSettings())
    assert source.labels.kind == "group" and source.labels.names == ("left", "right")
    right = prep.prepare(source, prep.SourceIdentity("group", "right"))
    assert right.report.volume == pytest.approx(64.0)
    with pytest.raises(ValueError, match="no group named 'middle'"):
        prep.prepare(source, prep.SourceIdentity("group", "middle"))


def test_connected_pieces_are_the_fallback(engine, tmp_path):
    vertices, triangles = capsule()
    path = _obj(tmp_path / "loose.obj", [("", "", vertices, triangles), ("", "", CUBE, QUADS)])
    source = prep.import_source(engine, path, prep.ImportSettings())
    assert source.labels.kind == prep.WHOLE_FILE
    assert prep.default_identity(source) == prep.SourceIdentity()
    largest, other = (prep.prepare(source, prep.SourceIdentity(piece=i)) for i in (0, 1))
    assert largest.pieces == other.pieces == 2 and largest.report.pieces == other.report.pieces == 1
    assert largest.report.area > other.report.area and largest.ready and other.ready
    assert largest.report.volume == pytest.approx(64.0)  # The box has the larger surface.
    with pytest.raises(ValueError, match="2 pieces; piece 2 is missing"):
        prep.prepare(source, prep.SourceIdentity(piece=2))


def test_a_bone_that_stays_open_is_not_reduced(engine, tmp_path):
    vertices, triangles = capsule()
    path = _obj(tmp_path / "open.obj", [("o", "Open", vertices, triangles[: len(triangles) // 2])])
    source = prep.import_source(engine, path, prep.ImportSettings())
    result = prep.prepare(source, prep.default_identity(source))
    assert not result.ready and result.working is None and result.reduction is None
    assert result.report.holes_left >= 1 and result.report.boundary_edges > 0


def test_stl_files_use_the_whole_file(engine, tmp_path):
    vertices, triangles = capsule()
    path = tmp_path / "bone.stl"
    _stl(path, vertices[triangles])
    source = prep.import_source(engine, path, prep.ImportSettings(units=0.001))
    result = prep.prepare(source, prep.default_identity(source))
    assert source.labels.kind == prep.WHOLE_FILE and result.ready and result.report.welded > 0


def _obj(path, parts):
    lines, offset = [], 1
    for keyword, name, vertices, faces in parts:
        if keyword:
            lines.append(f"{keyword} {name}")
        lines += [f"v {x} {y} {z}" for x, y, z in vertices]
        lines += ["f " + " ".join(str(i + offset) for i in face) for face in faces]
        offset += len(vertices)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _stl(path, corners):
    lines = ["solid bone"]
    for triangle in corners:
        points = [f"vertex {x} {y} {z}" for x, y, z in triangle]
        lines += ["facet normal 0 0 0", "outer loop", *points, "endloop", "endfacet"]
    path.write_text("\n".join([*lines, "endsolid bone"]) + "\n", encoding="utf-8")


def test_a_placed_plane_is_stored_like_a_fitted_one():
    vertices = np.array([[0, 0, 0], [2, 0, 0], [0, 2, 0], [0, 0, 2]], float)
    triangles = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]])
    mirror = prep.placed_mirror(vertices, triangles, (5.0, 9.0, 9.0), (-2.0, 0.0, 0.0), 1)
    assert mirror.plane.normal == (1.0, 0.0, 0.0) and mirror.side == -1
    assert mirror.plane.point[0] == 5.0 and 0 < mirror.plane.point[1] < 2
    same = prep.placed_mirror(vertices, triangles, (5.0, 0.0, 0.0), (1.0, 0.0, 0.0), -1)
    assert same == mirror
