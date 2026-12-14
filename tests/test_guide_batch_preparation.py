"""Exact transfer and admission of guide batches built from independent parts."""
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from anthroforge.avbd_runtime import batch_contours, batch_enclosure


def test_ancestry_preserves_duplicates_signed_zero_and_winding():
    points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.], [-0., 0., 0.]])
    faces = np.array([[3, 1, 2], [2, 1, 3]], dtype="<i4")
    current = points[[0, 2, 1, 3]]
    current[3, 0] = np.nextafter(0., 1.)
    changed = np.array([[0, 2, 1], [1, 2, 3]], dtype="<i4")
    vertices, parents = batch_enclosure.ancestry((current, changed), (points, faces))
    assert vertices.tolist() == [3, 2, 1, -1]
    assert parents.tolist() == [1, -1]
    assert vertices.dtype == parents.dtype == np.dtype("<i4")


def test_remesh_respects_combined_workspace(monkeypatch):
    settings = dict(edge=2., pitch=1., sigma=.9, radius=2.3)
    body = SimpleNamespace(bounding_box=lambda: (0, 0, 0, .01, .01, .01), surface_area=lambda: .001)
    pair = [(body, 1.)] * 2
    monkeypatch.setattr(batch_contours, "memory_budget", lambda: 2_000_000)
    assert batch_contours.parallelism(pair, settings) == 2
    assert batch_contours.parallelism(pair[:1], settings) == 1
    monkeypatch.setattr(batch_contours, "memory_budget", lambda: 800_000)
    assert batch_contours.parallelism(pair, settings) == 1
    with pytest.raises(ValueError, match="grid"):
        batch_contours.parallelism(pair, settings | dict(pitch=.1))


def reverse_completion(ready):
    def remesh(folder, body, settings, multiplier, quality):
        if body == "left":
            assert ready.wait(5)
        else:
            ready.set()
        return body, 0

    return remesh


def test_parallel_solids_constructed_in_authored_order(monkeypatch, tmp_path):
    inputs = ({"group": [("left", 1.), ("right", 2.)]}, {}, {})
    built = []
    monkeypatch.setattr(batch_enclosure, "prepare_hulls", lambda *_: inputs)
    monkeypatch.setattr(batch_enclosure, "components", lambda solids, _: solids)
    monkeypatch.setattr(batch_contours, "parallelism", lambda *_: 2)
    monkeypatch.setattr(batch_contours, "remesh", reverse_completion(Event()))
    monkeypatch.setattr(batch_contours, "checked_solid", lambda body, _: built.append(body))
    _, bodies, _, scales = batch_enclosure.contours(Mock(), Mock(), tmp_path)
    assert built == bodies == ["left", "right"]
    assert scales == [1., 2.]


def test_failed_screen_is_never_sent_to_solver(monkeypatch, tmp_path):
    item = np.zeros((1, 3)), np.zeros((1, 3), dtype="<i4")
    stage = SimpleNamespace(parent=tmp_path, frame=None)
    run = SimpleNamespace(steps=[Mock()], stages=stage, meshes=[item], raw=[item])
    local = Mock()
    monkeypatch.setattr(batch_enclosure.worker, "module", lambda _: local)
    monkeypatch.setattr(batch_enclosure, "seed", lambda *_: (item, None))
    local.require_valid.side_effect = ValueError("invalid seed")
    with pytest.raises(ValueError, match="invalid seed"):
        batch_enclosure.solve(run, SimpleNamespace(slots=(0,)), tmp_path, None, [])
    local.run_solver.assert_not_called()
    assert stage.parent == tmp_path
