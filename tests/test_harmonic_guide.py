"""Harmonic prediction uses the ordinary anonymous gather, executor and reduction."""

from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from anthroforge.application.preferences import PreferenceStore
from anthroforge.core.attachment_graph import FrameRule, Source
from anthroforge.core.entities import IDENTITY
from anthroforge.native import attachment_executor, point_attachment_adapter


def weighted_graph():
    triangle = np.eye(3)
    normal = np.tile([0., 0.6, 0.8], (3, 1))
    poses = {"one": IDENTITY, "two": IDENTITY}
    sources = tuple(Source(k, k, triangle + i, IDENTITY, IDENTITY, normals=normal)
                    for i, k in enumerate(poses))
    bindings = np.zeros((2, 28))
    bindings[:, :6] = [0, 1, 2, 0.2, 0.3, 0.5]
    bindings[:, 17] = 2
    arrays = dict(vertices=np.zeros((1, 3)), point_ids=np.array([0, 0]), targets=np.arange(2),
                  bindings=bindings, references=np.zeros((2, 3)), weights=np.array([0.25, 0.75]))
    return point_attachment_adapter.gather(poses, sources, arrays, rule=FrameRule.SMOOTH_EDGE)


@pytest.mark.parametrize("backend", ["cpu", "cuda"])
def test_numeric_frame_uses_interpolated_normal_and_blends_sources(backend):
    graph = weighted_graph()
    matrices, status = attachment_executor.execute(graph, Event(), backend)
    output = list(graph.poses).index("point:0")
    expected = np.array([0.2, 0.3, 0.5]) + 2 * np.array([0, 0.6, 0.8]) + 0.75
    assert not status.any()
    np.testing.assert_allclose(matrices[output, [3, 7, 11]], expected, atol=1e-12)


@pytest.mark.parametrize("normals", [None, np.ones((2, 3))])
def test_invalid_smooth_frame_buffers_are_rejected_after_plan_reuse(normals):
    graph = weighted_graph()
    attachment_executor.packed(graph)
    source = replace(graph.sources[0], normals=normals)
    with pytest.raises(ValueError, match="one normal per surface vertex"):
        attachment_executor.packed(replace(graph, sources=(source, graph.sources[1])))


def test_older_preferences_default_and_harmonic_survives_restart(tmp_path):
    path = tmp_path / "preferences.json"
    path.write_text('{"schema":1,"values":{"routing_backend":"CUSTOM"}}')
    assert PreferenceStore(path).value.guide_update == "KINETIC"
    PreferenceStore(path).update(guide_update="HARMONIC")
    assert PreferenceStore(path).value.guide_update == "HARMONIC"
    with pytest.raises(ValueError):
        PreferenceStore(path).update(guide_update="unknown")
