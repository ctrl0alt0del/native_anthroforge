"""Standalone hooks move free Points and Curve elements at evaluation (specification_052 §6)."""

import numpy as np
import pytest

from anthroforge.application import point_evaluation, storage


def free_point(session, position=(0.0, 0.0, 0.0)):
    return session.command("construction.point.create", position=list(position))


def position(session, key):
    item = session.document.object(key)
    return np.array(point_evaluation.position(session.engine, session.document, item))


def polyline(session):
    points = [dict(position=p) for p in ((0, 0, 0), (1, 0, 0))]
    key = session.command("curve.create", points=points, engine="POLYLINE")
    session.wait()
    return key


def path(session, key):
    item = session.document.object(key)
    assert item.result.status == "ready", item.result.error
    return session.resources.paths[item.result.asset].path.array()[:, :3].copy()


def element(session, curve, index, part="point"):
    point = session.document.object(curve).points[index].id
    return dict(kind="CURVE", target=curve, part=f"{point}:{part}")


def move(session, hook, offset):
    centre = np.reshape(session.document.control(hook).matrix, (4, 4))[:3, 3]
    values = [*(centre + offset), 0, 0, 0, 1, 1, 1]
    session.command("control.transform", control=hook, values=values)
    session.wait()


def test_weighted_point_follows_the_hook_without_changing_authored_data(session):
    key = free_point(session)
    hook = session.command("hook.create", elements=[dict(kind="POINT", target=key)])
    session.command("hook.weight", control=hook, element=dict(kind="POINT", target=key), value=0.5)
    move(session, hook, [0, 0, 1])
    np.testing.assert_allclose(position(session, key), [0, 0, 0.5], atol=1e-12)
    assert session.document.object(key).position == (0.0, 0.0, 0.0)


def test_disabling_or_unlinking_restores_the_authored_shape(session):
    key = free_point(session, (1, 2, 3))
    ref = dict(kind="POINT", target=key)
    hook = session.command("hook.create", elements=[ref])
    move(session, hook, [0, 1, 0])
    np.testing.assert_allclose(position(session, key), [1, 3, 3], atol=1e-12)
    session.command("hook.update", control=hook, enabled=False)
    np.testing.assert_allclose(position(session, key), [1, 2, 3], atol=1e-12)
    session.command("hook.update", control=hook, enabled=True, strength=0.25)
    np.testing.assert_allclose(position(session, key), [1, 2.25, 3], atol=1e-12)
    session.command("hook.unlink", control=hook, elements=[ref])
    np.testing.assert_allclose(position(session, key), [1, 2, 3], atol=1e-12)


def test_hooked_curve_point_moves_the_path_and_leaves_the_other_end(session):
    curve = polyline(session)
    before = path(session, curve)
    hook = session.command("hook.create", elements=[element(session, curve, 0)])
    session.wait()
    np.testing.assert_allclose(path(session, curve), before, atol=1e-12)
    move(session, hook, [0, 0, 2])
    after = path(session, curve)
    np.testing.assert_allclose(after[0], before[0] + [0, 0, 2], atol=1e-9)
    np.testing.assert_allclose(after[-1], before[-1], atol=1e-9)
    assert session.document.object(curve).points[0].position == (0, 0, 0)


def test_two_hooks_add_their_offsets(session):
    key = free_point(session)
    ref = dict(kind="POINT", target=key)
    first = session.command("hook.create", elements=[ref])
    second = session.command("hook.create", elements=[ref])
    move(session, first, [1, 0, 0])
    move(session, second, [0, 1, 0])
    np.testing.assert_allclose(position(session, key), [1, 1, 0], atol=1e-12)


def test_rebind_captures_the_current_frame(session):
    key = free_point(session)
    hook = session.command("hook.create", elements=[dict(kind="POINT", target=key)])
    move(session, hook, [0, 0, 1])
    session.command("hook.rebind", control=hook)
    np.testing.assert_allclose(position(session, key), [0, 0, 0], atol=1e-12)


def test_link_is_one_undoable_change(session):
    first, second = free_point(session), free_point(session, (2, 0, 0))
    hook = session.command("hook.create", elements=[dict(kind="POINT", target=first)])
    session.command("hook.link", control=hook, elements=[dict(kind="POINT", target=second)])
    assert len(session.document.control(hook).bindings) == 2
    session.command("undo")
    assert len(session.document.control(hook).bindings) == 1


def test_guide_derived_objects_cannot_be_hooked(session, monkeypatch):
    from tests.test_skin_jobs import build, imported

    imported(session, monkeypatch)
    build(session)
    anchor = session.command("construction.point.create", position=[0, 0, 0.6], guided=True)
    with pytest.raises(ValueError, match="free Point"):
        session.command("hook.create", elements=[dict(kind="POINT", target=anchor)])
    with pytest.raises(ValueError, match="free Curve|kind"):
        session.command("hook.create", elements=[dict(kind="CURVE", target=anchor, part="x:point")])


def test_deleting_a_target_removes_its_bindings(session):
    key, other = free_point(session), free_point(session, (1, 0, 0))
    refs = [dict(kind="POINT", target=key), dict(kind="POINT", target=other)]
    hook = session.command("hook.create", elements=refs)
    session.command("object.delete", target=key)
    assert [b.element.target for b in session.document.control(hook).bindings] == [other]


def test_bindings_survive_save_and_open(session, tmp_path):
    key = free_point(session)
    hook = session.command("hook.create", elements=[dict(kind="POINT", target=key)])
    session.command("hook.weight", control=hook, element=dict(kind="POINT", target=key), value=0.3)
    move(session, hook, [0, 0, 1])
    path = tmp_path / "hooks.anthroforge"
    session.command("save", path=str(path), blocked_policy="wait")
    document, _ = storage.read_package(path, session.engine)
    assert document.control(hook).bindings == session.document.control(hook).bindings
    session.command("open", path=str(path))
    np.testing.assert_allclose(position(session, key), [0, 0, 0.3], atol=1e-12)


def test_hook_joins_its_targets_mirror_rule(session):
    from anthroforge.core.mirroring import MirrorInstance, MirrorRule

    key = free_point(session)
    hook = session.command("hook.create", elements=[dict(kind="POINT", target=key)])
    rule = MirrorRule("imported", enabled=True, scope=(key,))  # A free point mirrors only by scope.
    session.replace_document(mirror_rules=(rule,))
    instances = session.document.mirrors.instances
    assert MirrorInstance(key, "imported").id in instances
    assert MirrorInstance(hook, "imported").id in instances
    session.command("hook.unlink", control=hook, elements=[dict(kind="POINT", target=key)])
    assert MirrorInstance(hook, "imported").id not in session.document.mirrors.instances


def test_native_weighted_hook_scales_the_transform_by_weight_and_strength(session):
    from anthroforge.native.construction import weighted_hook

    engine = session.engine
    turn = engine.transform([0, 0, 2, 0, 0, 90, 1, 1, 1])  # Rotate about Z, then lift.
    points = np.array([[1.0, 0, 0], [1.0, 0, 0], [0, 0, 0]])
    moved = weighted_hook(engine, points, turn, (1.0, 0.5, 0.0), 0.5, 0)
    full = engine.world_point(turn, (1.0, 0, 0))
    np.testing.assert_allclose(moved[0], points[0] + 0.5 * (np.asarray(full) - points[0]))
    np.testing.assert_allclose(moved[1], points[1] + 0.25 * (np.asarray(full) - points[1]))
    np.testing.assert_allclose(moved[2], points[2])
