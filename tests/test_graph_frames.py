"""Graph frames (architecture_052 A4): rigid control frames at rest and deformed, from the native
skinning's per-sample frames."""

from dataclasses import replace

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from anthroforge.application import graph_frames, graph_skin_cache
from anthroforge.application import graph_scp_file as codec
from anthroforge.application.graph_editor import prepared_graph
from anthroforge.core.graph_controls import KeyControl, MidControl
from anthroforge.native import bone_graph
from anthroforge.native.bone_skin import rest_controls
from anthroforge.native.mesh import GeometryEngine
from tests.graph_fixtures import add_graph, graph_path


@pytest.fixture(scope="module")
def built():
    document = codec.load(graph_path("branched"))
    graph = document.graph
    return prepared_graph(GeometryEngine(), document).build(graph.threshold, graph.rules)


def test_rest_values_leave_every_frame_at_rest(built):
    frames = graph_frames.control_frames(built, rest_controls(len(built.arrays["control_kind"])))
    assert np.allclose(frames.deformed, frames.rest)
    assert np.allclose(frames.rest[:, :3, 3], built.arrays["control_points"])
    assert np.allclose(frames.samples.rotation, np.eye(3))
    assert np.allclose(frames.samples.current, frames.samples.rest)
    rotations = frames.rest[:, :3, :3]
    assert np.allclose(rotations @ rotations.transpose(0, 2, 1), np.eye(3))
    assert np.allclose(np.linalg.det(rotations), 1)


def test_moving_every_control_alike_translates_every_frame(built):
    values = rest_controls(len(built.arrays["control_kind"]))
    values[:, :3] = (4.0, -2.0, 1.5)
    frames = graph_frames.control_frames(built, values)
    assert np.allclose(frames.deformed[:, :3, :3], frames.rest[:, :3, :3])
    assert np.allclose(frames.deformed[:, :3, 3], frames.rest[:, :3, 3] + (4.0, -2.0, 1.5))


def test_a_moved_handle_bends_the_frames_beside_it(built):
    frames, moved = _moved_handle(built)
    keys = frames.keys
    assert np.allclose(frames.deformed[moved, :3, 3], frames.rest[moved, :3, 3] + (0, 0, 20))
    tilt = [_angle(frames.deformed[k], frames.rest[k]) for k in range(len(keys))]
    assert max(tilt) > 1.0 and np.isclose(min(tilt), 0, atol=1e-6)


def test_the_sample_rotation_turns_the_rest_tangent_onto_the_deformed_curve(built):
    frames, moved = _moved_handle(built)
    offsets = built.arrays["sample_offsets"]
    sample = graph_frames.control_samples(built.arrays)[moved]
    branch = int(np.searchsorted(offsets, sample, side="right")) - 1
    samples, first, last = frames.samples, offsets[branch], offsets[branch + 1]
    for k in range(first + 1, last - 1):
        chord = samples.current[k + 1] - samples.current[k - 1]
        turned = samples.rotation[k] @ built.arrays["tangents"][k]
        assert np.dot(turned, chord / np.linalg.norm(chord)) > np.cos(np.radians(3))


def test_a_spun_end_turns_its_frame_by_the_spin(built):
    values = rest_controls(len(built.arrays["control_kind"]))
    end = int(np.flatnonzero(built.arrays["control_kind"] == 0)[0])
    values[end, 3:6] = (0.0, 0.0, 0.4)
    frames = graph_frames.control_frames(built, values)
    expected = Rotation.from_rotvec((0, 0, 0.4)).as_matrix() @ frames.rest[end, :3, :3]
    assert np.allclose(frames.deformed[end, :3, :3], expected, atol=1e-6)


def test_frames_are_found_by_control_identity(built):
    frames = graph_frames.control_frames(built, rest_controls(len(built.arrays["control_kind"])))
    assert np.array_equal(frames.frame(frames.keys[3], deformed=False), frames.rest[3])
    with pytest.raises(ValueError, match="k999999 is not in the built graph"):
        frames.frame(KeyControl(999999))


def _moved_handle(built):
    values = rest_controls(len(built.arrays["control_kind"]))
    keys = graph_frames.control_keys.keys(built.arrays)
    moved = next(k for k, key in enumerate(keys) if isinstance(key, MidControl))
    values[moved, :3] = (0.0, 0.0, 20.0)
    return graph_frames.control_frames(built, values), moved


def _angle(a, b):
    cosine = (np.trace(a[:3, :3] @ b[:3, :3].T) - 1) / 2
    return np.degrees(np.arccos(np.clip(cosine, -1, 1)))


def test_an_scp_publishes_the_frames_of_its_stored_control_values(session):
    entity = add_graph(session, "branched")
    item = session.document.entity(entity)
    asset = session.assets[item.primitive.source]
    arrays = graph_skin_cache.built(session.engine, asset, item.construction).arrays
    key = graph_frames.control_keys.keys(arrays)[0]
    edit = (key, (1.0, 2.0, 3.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0))
    value = replace(item.construction, controls=(edit,))
    frames = graph_skin_cache.frames(session.engine, asset, value)
    assert np.allclose(
        frames.frame(key)[:3, 3], frames.frame(key, deformed=False)[:3, 3] + (1, 2, 3)
    )


def test_coincident_branch_samples_have_rigid_frames_at_rest():
    doc = codec.load(graph_path("branched"))
    graph, working = doc.graph, doc.preparation.working
    mesh = (working.vertices, working.triangles)
    arrays = dict(graph.built, tangents=np.zeros_like(graph.built["tangents"]))
    restored = bone_graph.restore(GeometryEngine(), arrays, mesh, graph.twins)
    frames = graph_frames.control_frames(restored, rest_controls(len(arrays["control_kind"])))
    assert np.allclose(frames.rest[:, :3, :3], np.eye(3))
    assert np.allclose(frames.deformed, frames.rest)
