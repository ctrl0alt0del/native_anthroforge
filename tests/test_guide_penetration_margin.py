"""Bone surface penetration is limited across whole triangles in model units."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from anthroforge.application import guide_attachment_audit as audit
from anthroforge.application import guide_audit
from anthroforge.application.skin_avbd_capture import write_meshes
from tests.conftest import CUBE


def scene(session, folder, offsets, bone):
    cube = session.engine.import_mesh(CUBE, 1, False)
    vertices, faces = cube.array(0), cube.array(3)
    np.vstack([vertices + [x, 0, 0] for x in offsets]).astype("<f8").tofile(folder / "latest.bin")
    np.vstack([faces + i * len(vertices) for i in range(len(offsets))]).astype("<i4").tofile(
        folder / "faces.bin"
    )
    for name in ("bones", "obstacles"):
        write_meshes(folder / (name + ".bin"), [(np.asarray(bone), np.array([[0, 1, 2]]), 0)])


@pytest.mark.parametrize("depth,valid", [(0, True), (0.0099, True), (0.01, True), (0.01001, False)])
def test_parallel_face_uses_inclusive_model_distance(session, tmp_path, depth, valid):
    x = 0.5 + depth
    scene(session, tmp_path, [0], [(x, -0.3, -0.2), (x, 0.35, -0.2), (x, 0, 0.3)])
    if valid:
        report = audit.execute(session.engine, 0, tmp_path)
        assert all(row["valid"] and not row["strict_valid"] for row in report.values())
        assert report["bones"]["max_sampled_depth"] == pytest.approx(depth)
    else:
        with pytest.raises(audit.ContainmentError, match="depth_exceeded"):
            audit.execute(session.engine, 0, tmp_path)


@pytest.mark.parametrize("gap,valid", [(0.018, True), (0.02, True), (0.024, False)])
def test_crossing_with_all_three_vertices_inside(session, tmp_path, gap, valid):
    x = 0.5 + gap / 2
    scene(session, tmp_path, [-x, x], [(-0.083, -0.1, 0), (0.123, -0.1, 0), (0.076, 0.1, 0)])
    if valid:
        row = audit.execute(session.engine, 0, tmp_path)["bones"]
        assert row["valid"] and row["outside"] == 0 and row["crossings"] == 1
    else:
        with pytest.raises(audit.ContainmentError):
            audit.execute(session.engine, 0, tmp_path)
        row = json.loads((tmp_path / "bones/margin.json").read_bytes())
        assert row["max_sampled_depth"] > 0.01


def test_physical_obstacle_can_independently_exceed_margin(session, tmp_path):
    scene(session, tmp_path, [0], [(0, 0, 0), (0, 0.1, 0), (0, 0, 0.1)])
    outside = np.array([(0.52, 0, 0), (0.52, 0.1, 0), (0.52, 0, 0.1)])
    write_meshes(tmp_path / "obstacles.bin", [(outside, np.array([[0, 1, 2]]), 0)])
    with pytest.raises(audit.ContainmentError, match="obstacles"):
        audit.execute(session.engine, 0, tmp_path)


def test_margin_preserves_shell_integrity(session, tmp_path):
    scene(session, tmp_path, [-0.3, 0.3], [(0, 0, 0), (0, 0.1, 0), (0, 0, 0.1)])
    with pytest.raises(ValueError):
        audit.execute(session.engine, 0, tmp_path)
    facts = json.loads((tmp_path / "bones/audit.json").read_bytes())
    assert facts["intersection_pairs"] > 0


def test_outer_layer_uses_same_bone_margin_and_preserves_tissue_clearance(session, tmp_path):
    x = 0.505
    scene(session, tmp_path, [0], [(x, 0, 0), (x, 0.1, 0), (x, 0, 0.1)])
    (tmp_path / "anatomy.bin").write_bytes((tmp_path / "bones.bin").read_bytes())
    (tmp_path / "bones").mkdir()
    (tmp_path / "bones/audit.json").write_text('{"valid": 0}')
    bones = guide_audit.skeletal_report(session.engine, 0, tmp_path)
    assert bones["valid"] and not bones["strict_valid"]
    report = dict.fromkeys(guide_audit.FAILURES, 0) | {"within_clearance_faces": 1}
    (tmp_path / "audit.json").write_text(json.dumps(report))
    with pytest.raises(ValueError, match="within_clearance_faces"):
        guide_audit.receipt(tmp_path, [SimpleNamespace(key="muscle")], bones)
