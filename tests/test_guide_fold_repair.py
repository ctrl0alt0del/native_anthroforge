"""A rejected displaced shell gets at most one local repair and a fresh whole-scene audit."""

import json
from unittest.mock import Mock

import numpy as np
import pytest

from anthroforge.application import guide_attachment_audit as audit
from anthroforge.application import outer_guide
from anthroforge.core.guide_clearance import Lengths
from anthroforge.native.mesh import NativeCancellation


def rejected(folder, pair, **failure):
    bones = folder / "bones"
    bones.mkdir()
    report = dict(valid=0, closed=1, intersection_pairs=1)
    details = dict(self=1, outside=0, crossings=0, degenerate=0) | failure
    (bones / "audit.json").write_text(json.dumps(report))
    (bones / "validation.json").write_text(json.dumps(details))
    (bones / "margin.json").write_text(json.dumps(dict(valid=0)))
    np.asarray(pair, dtype="<i4").tofile(bones / "intersection-pairs.bin")
    audit.receipt(folder)


def test_only_complete_self_intersection_evidence_can_trigger_repair(tmp_path):
    with pytest.raises(audit.Fold) as error:
        rejected(tmp_path, [2, 3])
    np.testing.assert_array_equal(error.value.pairs, [[2, 3]])


@pytest.mark.parametrize("pair,other", [
    ([2], {}), ([2, 3], dict(degenerate=1)), ([2, 3], dict(outside=1)),
])
def test_incomplete_and_mixed_failures_keep_original_rejection(tmp_path, pair, other):
    with pytest.raises(ValueError, match="failed bones validation") as error:
        rejected(tmp_path, pair, **other)
    assert not isinstance(error.value, audit.Fold)


def shell(session):
    vertices = np.array([[1., 1., 1.], [1., -1., -1.], [-1., 1., -1.], [-1., -1., 1.]])
    faces = [0, 1, 2, 0, 3, 1, 0, 2, 3, 1, 3, 2]
    return session.engine.create_mesh(vertices, faces, np.arange(0, 13, 3))


def checked(mesh, editable, inspect, cancel=0):
    positions = mesh.array(0).copy() * 1.1
    positions[0] = [.9, 1., 1.]
    lengths = Lengths.from_extent(1.)
    return outer_guide.checked(mesh, [], positions, editable, lengths, cancel, inspect)


def test_only_editable_vertices_move_and_final_audit_owns_result(session, monkeypatch):
    mesh = shell(session)
    correct = Mock()
    monkeypatch.setattr(outer_guide.guide_displacement, "correct", correct)
    inspect = Mock(side_effect=[audit.Fold("fold", np.array([[0, 1]])), {"accepted": True}])
    repaired, result = checked(mesh, np.array([True, False, False, False]), inspect)
    assert inspect.call_count == 2 and correct.call_count == 1
    original = inspect.call_args_list[0].args[0].array(0)
    np.testing.assert_array_equal(repaired.array(0)[1:], original[1:])
    assert not np.array_equal(original[0], repaired.array(0)[0])
    assert result["accepted"] and result["fold_repair"]["vertices"] == 1


def test_repeated_fold_is_never_published(session, monkeypatch):
    monkeypatch.setattr(outer_guide.guide_displacement, "correct", Mock())
    inspect = Mock(side_effect=audit.Fold("fold", np.array([[0, 1]])))
    with pytest.raises(audit.Fold):
        checked(shell(session), np.ones(4, bool), inspect)
    assert inspect.call_count == 2


@pytest.mark.parametrize("pair,active", [([-1, 0], True), ([1, 4], True), ([0, 1], False)])
def test_invalid_or_frozen_patch_cannot_retry(session, pair, active):
    inspect = Mock(side_effect=audit.Fold("fold", np.array([pair])))
    with pytest.raises(ValueError):
        checked(shell(session), np.full(4, active), inspect)
    assert inspect.call_count == 1


def test_cancellation_stops_local_solve(session):
    token = NativeCancellation(session.engine)

    def reject(mesh):
        token.set()
        raise audit.Fold("fold", np.array([[0, 1]]))

    inspect = Mock(side_effect=reject)
    with pytest.raises(ValueError, match="Cancel"):
        checked(shell(session), np.ones(4, bool), inspect, token.handle)
    assert inspect.call_count == 1


def test_accepted_guide_does_not_enter_fold_repair(session, monkeypatch):
    correct = Mock()
    monkeypatch.setattr(outer_guide.guide_displacement, "correct", correct)
    inspect = Mock(return_value={"valid": True})
    mesh, receipt = checked(shell(session), np.ones(4, bool), inspect)
    inspect.assert_called_once_with(mesh)
    correct.assert_not_called()
    assert receipt == {"valid": True}
