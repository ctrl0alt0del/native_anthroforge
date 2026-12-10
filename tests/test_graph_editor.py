"""Graph SCP editor operations and undo (specification §3, §5–7): the whole workflow runs headless
through shared operations; each gesture is one step whose undo restores cached results; stage
changes reset later work and say what they discard; mirrored editing stays exactly symmetric."""

import numpy as np
import pytest

from anthroforge.application import graph_control_keys as control_keys
from anthroforge.application import graph_editor as editor
from anthroforge.application import graph_editor_graph as graph_ops
from anthroforge.application import graph_editor_preparation as preparation_ops
from anthroforge.application import graph_editor_shape as shape_ops
from anthroforge.application import graph_mirroring as mirroring
from anthroforge.application import graph_preparation as prep
from anthroforge.application import graph_scp as scp
from anthroforge.application.graph_shape import SurfaceSettings
from anthroforge.native.mesh import GeometryEngine
from tests.test_graph_mirroring import PLANE, SOURCE, _bone
from tests.test_graph_preparation import CUBE, QUADS, _obj, _stl
from tests.test_native_skeleton import capsule

MIRROR = prep.Mirror(PLANE, SOURCE)


@pytest.fixture(scope="module")
def started(tmp_path_factory):
    engine = GeometryEngine()
    vertices, triangles = _bone(engine)
    path = tmp_path_factory.mktemp("source") / "bone.stl"
    _stl(path, vertices[triangles])
    return editor.start(engine, path)


@pytest.fixture(scope="module")
def extracted(started):
    session, state = started
    state = preparation_ops.set_mirror(session, state, MIRROR)
    return session, preparation_ops.extract(session, state)


@pytest.fixture(scope="module")
def mirrored(started):
    session, initial = started
    # This gesture fixture needs a paired branch handle at the original mesh resolution.
    state = preparation_ops.reprepare(session, initial, target=initial.preparation.bone.counts[3])
    state = preparation_ops.set_mirror(session, state, MIRROR)
    state = preparation_ops.extract(session, state)
    return session, graph_ops.set_graph_mirroring(session, state, True)


def test_new_from_mesh_prepares_the_bone(started):
    session, state = started
    document = state.document
    assert document.preparation.working is not None and state.preparation.ready
    assert document.inputs.sha256 == scp.content_hash(document.inputs.data)
    assert document.graph is None and document.shape is None
    mirror, residual = preparation_ops.fit_mirror(session, state)
    assert np.isclose(np.linalg.norm(mirror.plane.normal), 1.0) and residual.rms >= 0
    assert mirror.side in (-1, 1)


def test_extraction_enters_the_graph_stage_with_defaults(extracted):
    _, state = extracted
    graph, shape = state.document.graph, state.document.shape
    assert graph.threshold == graph_ops.THRESHOLD and graph.rules == graph_ops.RULES
    assert len(shape.controls) == len(graph.built["control_kind"]) and shape.rotation == scp.LOCAL
    assert np.allclose(state.shaped, shape.rest.vertices, atol=1e-9)


def test_undo_restores_cached_results(extracted):
    session, state = extracted
    history = editor.History(state)
    history.push(graph_ops.set_threshold(session, state, 0.0))
    assert len(history.current.document.graph.built["branch_kind"]) > len(
        state.document.graph.built["branch_kind"]
    )
    assert history.undo() is state and history.current.built is state.built
    assert history.redo().document.graph.threshold == 0.0 and not history.can_redo
    with pytest.raises(ValueError, match="document"):
        history.refine(editor.EditorState(state.document))


def test_delete_restore_and_merge_change_the_graph(extracted):
    session, state = extracted
    full = graph_ops.set_threshold(session, state, 0.0)
    kinds = full.document.graph.built["branch_kind"]
    leaf = int(np.flatnonzero(kinds == graph_ops.LEAF)[0])
    deleted = graph_ops.delete_branch(session, full, leaf)
    assert len(deleted.document.graph.built["branch_kind"]) < len(kinds)
    pruned = graph_ops.pruned_branches(deleted)
    assert pruned and all(len(samples) >= 2 for _, samples in pruned)
    restored = graph_ops.restore_branch(session, deleted, pruned[0][0])
    assert len(restored.document.graph.built["branch_kind"]) == len(kinds)
    with pytest.raises(ValueError, match="end branch"):
        graph_ops.delete_branch(session, full, int(np.flatnonzero(kinds != graph_ops.LEAF)[0]))


def test_merging_joins_the_two_junctions_of_a_branch(extracted):
    session, state = extracted
    full = graph_ops.set_threshold(session, state, 0.0)
    built = full.document.graph.built
    internal = np.flatnonzero(built["branch_kind"] == graph_ops.INTERNAL)
    merged = graph_ops.merge_branch(session, full, int(internal[0]))
    assert len(merged.document.graph.built["key_nodes"]) < len(built["key_nodes"])
    assert merged.document.graph.rules.collapse
    with pytest.raises(ValueError, match="two junctions"):
        graph_ops.merge_branch(session, full, int(np.flatnonzero(built["branch_kind"] == 0)[0]))


def test_a_graph_change_keeps_surviving_shape_edits_by_identity(extracted):
    """Codex review: a detail edit keeps each surviving control's values (architecture_052 A2);
    a Prepare change still resets them."""
    session, state = extracted
    controls = state.document.shape.controls.copy()
    controls[0, :3] = 0.05
    edited = shape_ops.set_controls(state, controls)
    assert graph_ops.edit_resets(edited) == ("edits of the controls it removes",)
    assert preparation_ops.resets(edited) == ("graph", "shape edits")
    changed = graph_ops.set_threshold(session, edited, 1.0)
    key = control_keys.keys(edited.built.arrays)[0]
    index = control_keys.keys(changed.built.arrays).index(key)
    assert np.allclose(changed.document.shape.controls[index, :3], 0.05)
    assert changed.document.shape.rest is edited.document.shape.rest


def test_a_preparation_change_resets_the_graph(extracted):
    session, state = extracted
    halved = preparation_ops.set_mirror_half(session, state, True)
    assert halved.document.graph is None and halved.document.preparation.mirror_half
    assert not np.array_equal(
        halved.document.preparation.working.vertices, state.document.preparation.working.vertices
    )
    regraphed = preparation_ops.extract(session, halved)
    assert regraphed.document.graph is not None
    target = preparation_ops.reprepare(session, state, target=2000)
    assert target.document.graph is None and target.document.preparation.mirror == MIRROR


def test_mirrored_editing_stays_symmetric(mirrored):
    session, state = mirrored
    control, points = _paired_handle(state), state.document.graph.built["control_points"]
    points = points.reshape(-1, 3)
    moved = graph_ops.slide_handle(session, state, control, points[control] + (0.0, 0.1, 0.1))
    moved_points = moved.document.graph.built["control_points"].reshape(-1, 3)
    reflected = mirroring.reflect_point(PLANE, moved_points[control])
    assert np.allclose(moved_points[moved.document.graph.twins[control]], reflected, atol=1e-12)
    controls = moved.document.shape.controls.copy()
    controls[control, :6] = (0.1, 0.05, 0.0, 0.2, 0.0, 0.1)
    shaped = shape_ops.set_controls(moved, controls).document.shape.controls
    twin = moved.document.graph.twins[control]
    assert np.allclose(shaped[twin], mirroring.reflect_row(PLANE, shaped[control]), atol=1e-15)


def test_fk_root_rotation_mode_and_surface_settings(extracted):
    session, state = extracted
    rooted = shape_ops.set_fk_root(shape_ops.set_rotation_mode(state, scp.FK), 0)
    assert shape_ops.fk_root(rooted) == 0 and rooted.document.shape.rotation == scp.FK
    turned = shape_ops.fk_rotate(rooted, len(rooted.document.shape.controls) - 1, (0.0, 0.0, 0.3))
    edited = shape_ops.set_controls(rooted, turned)
    resurfaced = shape_ops.set_surface(session, edited, SurfaceSettings(600, 4))
    assert np.array_equal(resurfaced.document.shape.controls, edited.document.shape.controls)
    assert len(resurfaced.document.shape.rest.triangles) <= 600
    with pytest.raises(ValueError):
        shape_ops.set_rotation_mode(state, "twist")


def test_gizmo_operations_change_one_control(extracted):
    _, state = extracted
    rest = state.document.shape.controls
    moved = shape_ops.moved(state, 2, (0.01, 0.0, -0.02))
    assert np.allclose(moved[2, :3], rest[2, :3] + (0.01, 0.0, -0.02))
    assert np.array_equal(np.delete(moved, 2, axis=0), np.delete(rest, 2, axis=0))
    twice = shape_ops.turned(
        shape_ops.set_controls(state, shape_ops.turned(state, 2, (0, 0, 0.2))), 2, (0, 0, 0.3)
    )
    assert np.allclose(twice[2, 3:6], (0.0, 0.0, 0.5))
    scaled = shape_ops.scaled(state, 2, (1.0, 1.2, 0.8))
    assert np.allclose(scaled[2, 6:9], rest[2, 6:9] * (1.0, 1.2, 0.8))
    edited = shape_ops.set_controls(state, scaled)
    assert np.array_equal(shape_ops.reset(edited, 2), rest)
    assert np.array_equal(shape_ops.reset(edited), rest)
    with pytest.raises(ValueError, match="control"):
        shape_ops.moved(state, len(rest), (0, 0, 0))


def test_gizmo_operations_on_a_mirrored_graph_stay_symmetric(mirrored):
    _, state = mirrored
    control, twins = _paired_handle(state), state.document.graph.twins
    values = shape_ops.symmetric(state, shape_ops.moved(state, control, (0.0, 0.01, 0.02)))
    reflected = mirroring.reflect_row(PLANE, values[control])
    assert np.allclose(values[twins[control]], reflected, atol=1e-15)
    midline = int(np.flatnonzero(twins == np.arange(len(twins)))[0])
    turned = shape_ops.turned(state, midline, (0.3, 0.2, 0.1))
    stored = shape_ops.symmetric(state, turned)
    assert np.allclose(stored[midline], mirroring.reflect_row(PLANE, stored[midline]), atol=1e-12)


def test_saved_work_reopens_as_it_was(mirrored, tmp_path):
    session, state = mirrored
    controls = state.document.shape.controls.copy()
    controls[1, :3] = (0.0, 0.0, 0.1)
    state = shape_ops.set_controls(state, controls)
    path, again = tmp_path / "bone.afgraph", tmp_path / "again.afgraph"
    editor.save(state, path)
    reopened_session, reopened = editor.open_file(session.engine, path)
    assert np.array_equal(reopened.shaped, state.shaped)
    editor.save(reopened, again)
    assert again.read_bytes() == path.read_bytes()
    assert reopened_session.source.mesh.counts == session.source.mesh.counts
    resumed = graph_ops.set_threshold(reopened_session, reopened, 0.0)
    assert resumed.document.graph.mirrored


def _paired_handle(state):
    """A mid-branch handle off the midline."""
    graph = state.document.graph
    paired = (graph.twins != np.arange(len(graph.twins))) & (graph.built["control_kind"] == 2)
    return int(np.flatnonzero(paired)[0])


def test_a_property_write_on_a_mirrored_bone_moves_the_twin_too(mirrored, session, tmp_path):
    """Codex review: properties and drivers write control values through the same symmetric
    rule as the editor and `graph.controls.set`."""
    _, state = mirrored
    path = tmp_path / "mirrored.afgraph"
    editor.save(state, path)
    entity = session.command("import", path=str(path))["entity_id"]
    session.wait()
    control, twins = _paired_handle(state), state.document.graph.twins
    keys = session.document.entity(entity).construction.keys
    path_of = ["construction", "controls", keys[control].text(), "dz"]
    session.command("property.set", reference=dict(target=entity, path=path_of), value=0.02)
    rows = dict(session.document.entity(entity).construction.controls)
    reflected = mirroring.reflect_row(PLANE, np.asarray(rows[keys[control]]))
    np.testing.assert_allclose(rows[keys[int(twins[control])]], reflected, atol=1e-12)


def test_reduction_percent_follows_selected_object(tmp_path):
    points, tris = capsule(100, 32)
    pair = [("o", "Large", points, tris), ("o", "Small", CUBE, QUADS)]
    session, state = editor.start(GeometryEngine(), _obj(tmp_path / "pair.obj", pair))
    assert state.preparation.keep_percent == 15
    assert state.preparation.working.counts[3] == 960
    state = preparation_ops.reprepare(session, state, keep_percent=25)
    assert state.preparation.working.counts[3] == 1600
    small = prep.SourceIdentity("object", "Small")
    state = preparation_ops.reprepare(session, state, identity=small)
    assert state.document.preparation.keep_percent == 25
    assert state.preparation.target == 12 and state.preparation.working.counts[0] == 8


def test_both_retention_settings_survive_reopen(extracted, tmp_path):
    session, state = extracted
    assert (
        state.document.preparation.keep_percent == state.document.shape.surface.keep_percent == 15
    )
    settings = SurfaceSettings(keep_percent=20)
    state = shape_ops.set_surface(session, state, settings)
    path = tmp_path / "percentage.afgraph"
    editor.save(state, path)
    _, reopened = editor.open_file(session.engine, path)
    assert reopened.document.preparation.keep_percent == 15
    assert reopened.document.shape.surface == state.document.shape.surface
    assert len(reopened.document.shape.rest.vertices) == 300
