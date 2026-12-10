"""End-to-end construction contracts: dependency failures, history and persistence."""

import numpy as np
import pytest

from anthroforge.application.control_frames import display_frame
from anthroforge.application.geometry_ownership import collect
from anthroforge.core.construction import Curve, CurvePoint
from anthroforge.native import curve_editing
from tests.graph_fixtures import add_graph, bend


def create(session, parent=""):
    """A graph SCP with an accepted mesh; the SCP kind tests build on since 0.5.2."""
    return add_graph(session, parent=parent)


def mesh(session, entity):
    return session.assets[session.document.entity(entity).result.asset].mesh


def move_control(session, control, z):
    """Lift the hook by z from where it is (a hook is made at its elements' centre)."""
    centre = np.reshape(session.document.control(control).matrix, (4, 4))[:3, 3]
    values = [*(centre + (0.0, 0.0, z)).tolist(), 0, 0, 0, 1, 1, 1]
    session.command("control.transform", control=control, values=values)


def hook(session, entity, control=""):
    """Hook every control of the graph SCP, so the hook moves the whole bone; `control` links the
    SCP into an existing hook instead. A new hook follows the SCP unless it is jointed: a jointed
    SCP's pose reads its own joint control, so following it would be a cycle."""
    item = session.document.entity(entity)
    elements = [dict(kind="GRAPH", target=entity, part=k.text()) for k in item.construction.keys]
    if control:
        session.command("hook.link", control=control, elements=elements)
    else:
        control = session.command("hook.create", elements=elements)
        if item.joint is None:
            session.command("control.follow", control=control, entity=entity)
    session.command("wait", timeout=5)
    return control


def test_shape_edits_preserve_triangle_identity(session):
    entity = create(session)
    before = mesh(session, entity).array(3).copy()
    bend(session, entity)
    session.command("wait", timeout=5)
    np.testing.assert_array_equal(mesh(session, entity).array(3), before)


def test_point_translation_preserves_free_handle_offsets(session):
    point = CurvePoint(
        position=(1, 2, 3), left=(0, 2, 3), right=(2, 2, 3), left_mode="FREE", right_mode="FREE"
    )
    curve = Curve((point, CurvePoint(position=(4, 2, 3))))
    moved = curve_editing.point(session.engine, curve, 0, {"position": (2, 3, 4)})
    assert moved.left == (1, 3, 4) and moved.right == (3, 3, 4)


def test_aligned_handle_edit_moves_opposite_handle(session):
    point = CurvePoint(left=(-1, 0, 0), right=(2, 0, 0), left_mode="ALIGNED", right_mode="ALIGNED")
    curve = Curve((point, CurvePoint(position=(4, 0, 0))))
    changed = curve_editing.point(session.engine, curve, 0, {"left": (0, 1, 0)})
    np.testing.assert_allclose(changed.right, [0, -2, 0])


def test_cycle_finishes_preserves_result_and_can_be_broken(session):
    entity = create(session)
    control = hook(session, entity)
    previous = mesh(session, entity)
    session.command("control.follow", control=control, entity=control)
    session.command("wait", timeout=5)
    assert not session.scheduler.blocked
    assert session.document.entity(entity).result.status == "failed"
    assert mesh(session, entity) is previous
    session.command("control.delete", control=control)
    session.command("wait", timeout=5)
    assert session.document.entity(entity).result.status == "ready"


def test_control_cycle_can_be_removed_and_unrelated_geometry_runs(session):
    entity = create(session)
    a, b = hook(session, entity), session.command("control.create", entity=entity)
    session.command("control.follow", control=a, entity=b)
    session.command("control.follow", control=b, entity=a)
    other = create(session, entity)
    assert mesh(session, other).counts[0] > 0
    session.command("control.delete", control=b)
    session.command("wait", timeout=5)
    assert session.document.entity(entity).result.status == "ready"


def test_scp_deletion_detaches_control_in_world_frame(session):
    root = session.command("scp.empty", name="Group")
    entity = create(session, root)
    control = hook(session, entity)
    move_control(session, control, 0.3)
    session.command("wait", timeout=5)
    before = display_frame(session, session.document.control(control))
    session.command("scp.delete", entity=entity)
    item = session.document.control(control)
    assert not item.follow and not item.owners
    np.testing.assert_allclose(item.matrix, before)


def test_shared_hook_respects_manual_and_live_targets(session):
    a = create(session)
    b = create(session, a)
    control = hook(session, a)
    hook(session, b, control)
    session.command("update_mode", entity=b, mode="MANUAL")
    previous, top = mesh(session, b), mesh(session, a).bounds[5]
    move_control(session, control, 0.3)
    session.command("wait", timeout=5)
    assert mesh(session, b) is previous
    assert session.document.entity(b).result.status == "pending"
    assert mesh(session, a).bounds[5] == pytest.approx(top + 0.3)


def test_drag_intermediates_are_collected_after_history_commit(session):
    entity = create(session)
    control = hook(session, entity)
    baseline = len(session.assets)
    session.command("begin")
    for z in range(5):
        move_control(session, control, z * 0.01)
        session.command("wait", timeout=5)
    session.command("commit")
    collect(session)
    assert len(session.assets) <= baseline + 1


def test_retired_control_attachment_operation_rejects_without_mutation(session):
    entity = create(session)
    control = hook(session, entity)
    before = session.document
    with pytest.raises(ValueError, match="Unknown"):
        session.command("control.attach", control=control, support=entity)
    assert session.document is before


def test_pose_following_worker_does_not_wait_for_its_geometry_consumer(session):
    from anthroforge.application.task_schedulers import MeasuredTaskScheduler

    entity = create(session)
    control = hook(session, entity)
    top = mesh(session, entity).bounds[5]
    session.scheduler.task_schedulers["control_pose"] = MeasuredTaskScheduler()
    move_control(session, control, 0.4)
    session.command("wait", timeout=3)
    assert mesh(session, entity).bounds[5] == pytest.approx(top + 0.4)
    assert not session.scheduler.errors


def test_geometry_publication_does_not_change_pose_read_revision(session):
    from anthroforge.application.construction_policy import revisions
    from anthroforge.core.results import Port

    entity = create(session)
    ports = {Port(entity, "pose")}
    before = revisions(session.document, ports)
    bend(session, entity)
    session.command("wait", timeout=5)
    assert revisions(session.document, ports) == before
    session.command("scp.transform", entity=entity, values=[1, 0, 0, 0, 0, 0, 1, 1, 1])
    assert revisions(session.document, ports) != before


def test_switch_manual_pending_construction_to_live_evaluates(session):
    entity = create(session)
    top = mesh(session, entity).bounds[5]
    session.command("update_mode", entity=entity, mode="MANUAL")
    bend(session, entity)
    assert session.document.entity(entity).result.status == "pending"
    session.command("update_mode", entity=entity, mode="LIVE")
    session.command("wait", timeout=5)
    assert session.document.entity(entity).result.status == "ready"
    assert mesh(session, entity).bounds[5] > top


def test_new_primitives_remain_editable_in_focused_workspace(session):
    entity = create(session)
    session.command("workspace.create", name="Part", members=[entity])
    child = create(session, entity)
    bend(session, child)
    assert child in session.workspace.members


def test_deleted_support_detaches_and_recalculates_external_consumers(session):
    root = session.command("scp.empty", name="Group")
    support, target = create(session, root), create(session, root)
    control = session.command("control.create", entity=support)
    hook(session, target, control)
    session.command("scp.delete", entity=support)
    session.command("wait", timeout=5)
    assert session.document.entity(target).result.status == "ready"
    assert session.document.control(control).result.status == "ready"
