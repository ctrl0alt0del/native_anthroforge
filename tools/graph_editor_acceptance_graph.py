"""Graph and Shape stages, save and reopen, of the graph editor acceptance run."""

import hashlib

import numpy as np
from graph_editor_acceptance import (
    capture,
    click_at,
    descendants,
    drag,
    items,
    named,
    press,
    project,
    record,
    type_value,
    wait_idle,
)
from PySide6.QtCore import QPointF, Qt, QUrl
from PySide6.QtTest import QTest


def exercise(window, panel, output):
    detail(window, panel)
    mirroring(window, panel)
    delete_and_restore(window, panel)
    merge(window, panel)
    move_rest(window, panel)
    capture(window, "05-graph-refined")
    shape(window, panel)
    reset_confirmation(window, panel)
    files(window, panel, output)
    unsaved_prompt(window, panel)


def arrays(panel):
    return panel.current.built.arrays


def detail(window, panel):
    before = panel.state["graph"]["branches"]
    type_value(window, "Detail level", 1.5)
    graph = panel.state["graph"]
    assert graph["threshold"] == 1.5, panel.state["error"]
    record(
        "detail level 1.5",
        branches_before=before,
        branches=graph["branches"],
        pruned=graph["pruned"],
    )


def mirroring(window, panel):
    press(window, "Mirror-symmetric graph")
    wait_idle(panel)
    graph = panel.state["graph"]
    assert graph["mirrored"], panel.state["error"]
    twins = panel.current.document.graph.twins
    record(
        "graph mirroring",
        branches=graph["branches"],
        controls=graph["controls"],
        midline=int((twins == np.arange(len(twins))).sum()),
    )
    capture(window, "04-mirrored-graph")


def clear_point(window, panel, segments, owners, wanted):
    """A screen point on a segment of an owner in wanted, away from every control."""
    controls = [project(window, p) for p in panel.scene.picking.controls]
    for owner in wanted:
        for a, b in segments[owners == owner]:
            point = project(window, (a + b) / 2)
            if all(abs(point.x() - c.x()) + abs(point.y() - c.y()) > 24 for c in controls):
                return owner, point
    raise AssertionError("No clear point to pick")


def delete_and_restore(window, panel):
    picking, kinds = panel.scene.picking, arrays(panel)["branch_kind"]
    leaves = [int(b) for b in np.flatnonzero(kinds == 0)]
    branch, point = clear_point(window, panel, picking.segments, picking.branches, leaves)
    click_at(window, point)
    selection = panel.state["graph"]["selection"]
    assert selection and selection["kind"] == "branch", selection
    before = panel.state["graph"]["branches"]
    press(window, "Delete branch")
    after = panel.state["graph"]["branches"]
    assert after < before, panel.state["error"]
    record("delete branch", picked=selection["index"], branches_before=before, branches=after)
    restore(window, panel)


def restore(window, panel):
    picking = panel.scene.picking
    wanted = sorted(set(picking.pruned_index.tolist()))
    index, point = clear_point(window, panel, picking.pruned, picking.pruned_index, wanted)
    click_at(window, point)
    selection = panel.state["graph"]["selection"]
    assert selection and selection["kind"] == "pruned", selection
    before = panel.state["graph"]["branches"]
    press(window, "Restore branch")
    graph = panel.state["graph"]
    assert graph["branches"] > before, panel.state["error"]
    record("restore branch", branches_before=before, branches=graph["branches"])


def merge(window, panel):
    picking, kinds = panel.scene.picking, arrays(panel)["branch_kind"]
    internal = [int(b) for b in np.flatnonzero(kinds == 1)]
    if not internal:
        record("merge junctions", skipped="no branch between junctions at this detail")
        return
    _, point = clear_point(window, panel, picking.segments, picking.branches, internal)
    click_at(window, point)
    before = panel.state["graph"]["junctions"]
    press(window, "Merge junctions")
    after = panel.state["graph"]["junctions"]
    assert after < before, panel.state["error"]
    record("merge junctions", junctions_before=before, junctions=after)


def move_rest(window, panel):
    kinds = arrays(panel)["control_kind"]
    twins = panel.current.document.graph.twins
    movable = [int(c) for c in np.flatnonzero(kinds == 1) if twins[c] != c]
    movable = movable or [int(c) for c in np.flatnonzero(kinds == 2) if twins[c] != c]
    control = movable[0]
    start = project(window, arrays(panel)["control_points"][control])
    drag(window, start, start + QPointF(28, -20))
    wait_idle(panel)
    moves = panel.state["graph"]["moves"]
    assert moves >= 1, panel.state["error"]
    record("move rest point", control=control, moves=moves)


def shape(window, panel):
    press(window, "Shape")
    assert panel.state["stage"] == "Shape"
    control = select_control(window, panel)
    gizmo_move(window, panel, control)
    gizmo_rotate(window, panel, control)
    gizmo_scale(window, panel, control)
    type_value(window, "Width", 1.2)
    assert abs(controls(panel)[control, 7] - 1.2) < 1e-9, panel.state["error"]
    record("type width", width=float(controls(panel)[control, 7]))
    fk(window, panel, control)
    history(window, panel)
    capture(window, "06-shape")


def controls(panel):
    return np.asarray(panel.current.document.shape.controls)


def select_control(window, panel):
    kinds, twins = arrays(panel)["control_kind"], panel.current.document.graph.twins
    control = next(int(c) for c in np.flatnonzero(kinds == 2) if twins[c] != c)
    shown = np.asarray(arrays(panel)["control_points"]) + controls(panel)[:, 0:3]
    click_at(window, project(window, shown[control]))
    selection = panel.state["shape"]["selection"]
    assert selection and selection["index"] == control, selection
    assert named(window, "graphEditorGizmo").isVisible()
    return control


def gizmo_point(window, panel, offset):
    center = np.asarray(panel.state["gizmo"]["center"])
    size = named(window, "graphEditorViewport").property("gizmoSize")
    return project(window, center + size * np.asarray(offset, float))


def gizmo_move(window, panel, control):
    twin = int(panel.current.document.graph.twins[control])
    start = gizmo_point(window, panel, (0.7, 0, 0))
    end = gizmo_point(window, panel, (0.95, 0, 0))
    drag(window, start, end)
    capture(window, "06a-shape-move")
    values = controls(panel)
    assert abs(values[control, 0]) > 1e-6, panel.state["error"]
    record("gizmo move x", dx_mm=1000 * values[control, 0], twin_dx_mm=1000 * values[twin, 0])


def gizmo_rotate(window, panel, control):
    QTest.keyClick(window, Qt.Key_E)
    QTest.qWait(150)
    start = gizmo_point(window, panel, (0, 1, 0))
    end = gizmo_point(window, panel, (0, np.cos(0.25), np.sin(0.25)))
    drag(window, start, end)
    capture(window, "06b-shape-rotate")
    rotation = controls(panel)[control, 3:6]
    assert np.linalg.norm(rotation) > 1e-4, panel.state["error"]
    record("gizmo rotate", degrees=np.degrees(rotation).round(2).tolist())


def gizmo_scale(window, panel, control):
    QTest.keyClick(window, Qt.Key_R)
    QTest.qWait(150)
    start = project(window, panel.state["gizmo"]["center"])
    drag(window, start, start + QPointF(10, -10))
    capture(window, "06c-shape-scale")
    scale = controls(panel)[control, 6]
    assert abs(scale - 1) > 1e-4, panel.state["error"]
    record("gizmo scale", scale=float(scale))


def fk(window, panel, control):
    choose_rotation(window, "FK")
    assert panel.current.document.shape.rotation == "fk", panel.state["error"]
    QTest.keyClick(window, Qt.Key_E)
    before = controls(panel)
    start = gizmo_point(window, panel, (1, 0, 0))
    end = gizmo_point(window, panel, (np.cos(0.4), np.sin(0.4), 0))
    drag(window, start, end)
    carried = int((np.abs(controls(panel) - before).sum(axis=1) > 1e-9).sum())
    assert carried > 1, panel.state["error"]
    record("fk rotate", root=panel.state["shape"]["root"], controls_changed=carried)


def choose_rotation(window, text):
    """Open the rotation-mode combo box and click one of its options."""
    combo = next(i for i in items(window) if i.property("displayText") == "Local" and i.isVisible())
    click_at(window, combo.mapToScene(QPointF(combo.width() / 2, combo.height() / 2)))
    shown = (i for i in items(window) if i.property("text") == text and i.isVisible())
    option = next(i for i in shown if i is not combo)
    click_at(window, option.mapToScene(QPointF(option.width() / 2, option.height() / 2)))


def history(window, panel):
    document = panel.current.document
    QTest.keyClick(window, Qt.Key_Z, Qt.ControlModifier)
    QTest.qWait(150)
    undone = panel.current.document
    QTest.keyClick(window, Qt.Key_Z, Qt.ControlModifier | Qt.ShiftModifier)
    QTest.qWait(150)
    assert undone is not document and panel.current.document is document
    record("undo and redo", restored=True)


def reset_confirmation(window, panel):
    """A graph change after shape edits warns, resets them on confirmation, and undoes as one."""
    edited = controls(panel).copy()
    press(window, "Graph")
    type_value(window, "Detail level", 2.0)
    pending = panel.state["pending"]
    assert pending and "shape edits" in pending["resets"], pending
    capture(window, "06d-reset-warning")
    press(window, "Reset and apply")
    assert panel.state["pending"] is None and not panel.state["shape"]["edited"]
    QTest.keyClick(window, Qt.Key_Z, Qt.ControlModifier)
    QTest.qWait(150)
    assert np.array_equal(controls(panel), edited)
    record("reset warning", resets=pending["resets"], undo_restored_edits=True)
    press(window, "Shape")


def unsaved_prompt(window, panel):
    """Closing with unsaved changes asks; Cancel keeps the window and the file."""
    press(window, "Graph")
    type_value(window, "Detail level", 2.5)
    if panel.state["pending"]:
        press(window, "Reset and apply")
    assert panel.state["dirty"]
    window.close()
    QTest.qWait(200)
    capture(window, "08-unsaved-prompt")
    press(window, "Cancel")
    assert window.isVisible() and panel.state["dirty"] and panel.state["active"]
    record("unsaved prompt", cancel_keeps_file=True)


def files(window, panel, output):
    first, second = output / "l3.afgraph", output / "l3-again.afgraph"
    assert panel.saveAs(QUrl.fromLocalFile(str(first)).toString()), panel.state["error"]
    assert not panel.state["dirty"]
    panel.openFile(QUrl.fromLocalFile(str(first)).toString())
    wait_idle(panel)
    assert panel.state["fileName"] == first.name and panel.state["stage"] == "Shape"
    assert panel.saveAs(QUrl.fromLocalFile(str(second)).toString())
    same = (
        hashlib.sha256(first.read_bytes()).digest() == hashlib.sha256(second.read_bytes()).digest()
    )
    assert same, "Save, open and save again changed the file"
    record("save, reopen, save again", bytes=first.stat().st_size, identical=same)
    capture(window, "07-reopened")


__all__ = ["descendants"]
