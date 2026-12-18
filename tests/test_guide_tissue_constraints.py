"""A sheet may have a whole triangle on the welded edge of an inflated VCP."""

import numpy as np
import pytest

from anthroforge.application import guide_continuation, guide_tissue_constraints, skin_jobs
from anthroforge.core.skin import Skin, SkinStage


def welded_checkpoint():
    points = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
                       [.3, .6, .1], [.3, .6, 0]], dtype=float)
    base = points.copy()
    base[4] = base[5]
    upper = np.array([[0, 1, 2], [0, 2, 4], [2, 3, 4], [3, 0, 4]])
    lower = np.where(upper == 4, 5, upper)[:, ::-1]
    faces = np.vstack((upper, lower))
    obstacle = guide_tissue_constraints.padded(points, faces)
    return dict(closed0=points, tissue0=points, base0=base, tissue_faces0=faces,
                obstacle0=obstacle, obstacle_faces0=faces)


def export(tmp_path, arrays):
    written = {}

    def capture(path, meshes):
        written[path.stem] = meshes[0][:2]

    guide_continuation.write_peer(tmp_path, arrays, 0, capture)
    return written


def assert_closed(faces):
    edges = np.column_stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel()))
    directed = set(map(tuple, edges))
    assert len(directed) == len(edges)
    assert all((b, a) in directed for a, b in directed)


def test_saved_welded_rim_protects_both_sides_of_zero_thickness_tip(tmp_path):
    data = welded_checkpoint()
    before = {k: v.copy() for k, v in data.items()}
    result = export(tmp_path, data)
    points, faces = result["obstacle0"]
    assert_closed(faces)
    tip = points[np.linalg.norm(points - data["tissue0"][1], axis=1) < .001]
    assert tip[:, 2].min() < 0 < tip[:, 2].max()
    for key in ("tissue0", "base0"):
        np.testing.assert_array_equal(result[key][0], before[key])
        np.testing.assert_array_equal(result[key][1], before["tissue_faces0"])
    assert all(np.array_equal(data[k], v) for k, v in before.items())


def test_valid_proxy_keeps_its_stored_geometry(tmp_path):
    data = welded_checkpoint()
    faces = np.array([[0, 1, 2], [0, 3, 1], [1, 3, 2], [0, 2, 3]])
    data.update(obstacle_faces0=faces, obstacle0=data["obstacle0"][:4])
    points, indices = export(tmp_path, data)["obstacle0"]
    assert points is data["obstacle0"] and indices is faces


def test_invalid_material_pair_cannot_be_reinterpreted_as_a_welded_rim(tmp_path):
    data = welded_checkpoint()
    data["base0"][5, 0] += .01
    with pytest.raises(ValueError, match="material"):
        export(tmp_path, data)


def test_skeletal_retry_clears_the_worker_failure_only_after_acceptance():
    failure = "Arms and shoulders: AVBD draft worker failed (1). Guide extension batch/arms"
    skin = Skin(build_error=failure, construction_stale=True)
    assert skin_jobs.merge_stages(skin, {"layer_abc": SkinStage()}, "") == skin
    assert skin_jobs.merge_stages(skin, {}, "") == skin
    accepted = skin_jobs.merge_stages(skin, {"scp_guide": SkinStage()}, "")
    assert not accepted.build_error and accepted.construction_stale
    other = Skin(build_error="Reference initialization failed")
    assert skin_jobs.merge_stages(other, {"scp_guide": SkinStage()}, "") == other
    failed = skin_jobs.merge_stages(skin, {"scp_guide": SkinStage()}, "still blocked")
    assert failed.build_error == "still blocked"
