import numpy as np
import pytest

from anthroforge.application.session import Session
from anthroforge.core.entities import descendants


def move(session, entity, x=0.0, y=0.0, z=0.0, rotation=0.0, scale=1.0):
    session.command(
        "scp.transform", entity=entity, values=[x, y, z, 0, 0, rotation, scale, scale, scale]
    )
    session.command("wait")


def test_child_follows_parent_and_undo_redo(session, assembly):
    root, child = assembly
    move(session, root, z=session.document.entity(root).matrix[11] + 2.0)
    assert session.document.entity(child).matrix[11] == pytest.approx(2.0)
    session.command("undo")
    assert session.document.entity(child).matrix[11] == pytest.approx(0.0)
    session.command("redo")
    assert session.document.entity(child).matrix[11] == pytest.approx(2.0)


@pytest.mark.parametrize("follow", [True, False])
def test_origin_following_preserves_capture_pose(session, assembly, follow):
    """Since 0.5.2 an SCP child follows its parent's origin or a graph joint (stage D part 3)."""
    root, child = assembly
    before = session.document.entity(child).matrix
    session.command("scp.attachment", entity=child, follow_rotation=follow)
    session.command("wait")
    assert session.document.entity(child).matrix == pytest.approx(before)
    move(session, root, z=session.document.entity(root).matrix[11] + 2.0)
    assert session.document.entity(child).matrix[11] == pytest.approx(2.0)


def test_rotation_follow_can_be_disabled(session, assembly):
    root, child = assembly
    session.command("scp.attachment", entity=child, follow_rotation=False)
    session.command("wait")
    move(session, root, rotation=90.0)
    # Compare the rotation itself: Euler angles of a near-identity may decompose as 180, 180, 180.
    rotation = np.reshape(session.document.entity(child).matrix, (4, 4))[:3, :3]
    np.testing.assert_allclose(rotation, np.eye(3), atol=1e-9)


def test_origin_move_keeps_the_mesh_in_place(session, assembly):
    _, child = assembly
    item = session.document.entity(child)
    before = session.engine.world_point(item.matrix, item.geometry_offset)
    session.command("scp.origin", entity=child)
    session.command("wait")
    item = session.document.entity(child)
    assert session.engine.world_point(item.matrix, item.geometry_offset) == pytest.approx(before)
    session.command("scp.origin", entity=child)  # The origin is already at the anchor.
    session.command("wait")
    assert session.document.entity(child).matrix == pytest.approx(item.matrix)


def test_toggle_rebinds_current_pose(session, assembly):
    root, child = assembly
    session.command("attachments.enable", enabled=False)
    move(session, root, z=2.0)
    assert session.document.entity(child).matrix[11] == pytest.approx(0.0)
    session.command("attachments.enable", enabled=True)
    session.command("wait")
    assert session.document.entity(child).matrix[11] == pytest.approx(0.0)
    move(session, root, z=3.0)
    assert session.document.entity(child).matrix[11] == pytest.approx(1.0)


def test_manual_update_does_not_recapture_descendants(session, assembly):
    root, child = assembly
    session.command("update_mode", mode="MANUAL")
    move(session, root, z=session.document.entity(root).matrix[11] + 2.0)
    assert session.document.entity(child).matrix[11] == pytest.approx(0.0)
    session.command("evaluate")
    session.command("wait")
    assert session.document.entity(child).matrix[11] == pytest.approx(2.0)


def test_on_release_is_one_undo_step(session, assembly):
    root, child = assembly
    start = session.document.entity(root).matrix[11]
    session.command("update_mode", mode="ON_RELEASE")
    session.command("begin")
    session.command("scp.transform", entity=root, values=[0, 0, start + 2, 0, 0, 0, 1, 1, 1])
    assert session.document.entity(child).matrix[11] == pytest.approx(0.0)
    session.command("commit")
    session.command("wait")
    assert session.document.entity(child).matrix[11] == pytest.approx(2.0)
    session.command("undo")
    assert session.document.entity(root).matrix[11] == start


def test_focused_workspace_preserves_outside_dependencies(session, assembly):
    root, child = assembly
    session.command("workspace.create", name="Child", members=[child])
    with pytest.raises(ValueError, match="read-only"):
        session.command("scp.transform", entity=root, values=[0, 0, 2, 0, 0, 0, 1, 1, 1])
    move(session, child, x=2.0)
    assert session.document.entity(child).parent == root


def test_duplicate_remaps_and_cycle_is_rejected(session, assembly):
    root, child = assembly
    copy = session.command("scp.duplicate", entity=child)
    session.command("wait")
    assert copy != child
    assert session.document.entity(copy).parent == root
    with pytest.raises(ValueError, match="cycle"):
        session.command("scp.reparent", entity=child, parent=child)
    assert descendants(session.document.entities, root) == {root, child, copy}


def test_portable_project_and_no_persisted_undo(session, assembly, tmp_path):
    path = tmp_path / "assembly.anthroforge"
    session.command("save", path=str(path), blocked_policy="wait")
    expected = session.document.entities
    session.close()
    other = Session()
    try:
        other.command("open", path=str(path))
        other.command("wait")
        assert [e.matrix for e in other.document.entities] == [e.matrix for e in expected]
        assert len(other.history.entries) == 1
    finally:
        other.close()


def test_second_writer_rejected(session, assembly, tmp_path):
    path = tmp_path / "assembly.anthroforge"
    session.command("save", path=str(path), blocked_policy="wait")
    other = Session()
    try:
        with pytest.raises(ValueError, match="already open"):
            other.command("open", path=str(path))
    finally:
        other.close()
