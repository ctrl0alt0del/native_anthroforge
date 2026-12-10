"""Exercise the SCP graph editor window with real Qt input (specification §10, Use).

The whole workflow runs in the real window: New from mesh, repair report, mirror plane (fit and
gizmo drag), mirror half, extraction, detail level, graph mirroring, delete, restore and merge,
a moved rest point, shape edits with the gizmo, undo and redo, save, reopen and save again.
Native file dialogs are the only part replaced: the chosen paths go to the same slots.

    uv run --no-sync python tools/graph_editor_acceptance.py [mesh.stl]
"""

import json
import sys
from pathlib import Path

import numpy as np
from PySide6.QtCore import Q_ARG, Q_RETURN_ARG, QMetaObject, QPointF, Qt, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from shiboken6 import delete

from anthroforge.desktop.app import create_engine, open_controller
from anthroforge.desktop.qt_profiler import profiler_application
from anthroforge.desktop.runtime import native_runtime

OUTPUT = (Path(__file__).parents[1] / "build" / "graph-editor-acceptance").resolve()
MESH = Path("E:/development/bodyparts3d/FMA13074.stl")  # L3, a symmetric bone.
LOG: list[dict] = []


def descendants(item):
    pending, result = [item], []
    while pending:
        node = pending.pop()
        result.append(node)
        pending.extend(node.childItems())
    return result


def items(window):
    """Visual items and popup content, as far as Qt keeps them reachable."""
    found = descendants(window.contentItem())
    overlay = window.property("overlay")
    if overlay is not None:
        found += descendants(overlay)
    seen = {id(i) for i in found}
    return found + [i for i in window.findChildren(QQuickItem) if id(i) not in seen]


def named(window, name):
    return next(i for i in items(window) if i.objectName() == name)


def labelled(window, text, kind="text"):
    found = [i for i in items(window) if i.property(kind) == text and i.isVisible()]
    assert found, f"No visible control {text!r}"
    return found[0]


def click_at(window, point, button=Qt.LeftButton, modifier=Qt.NoModifier):
    QTest.mouseClick(window, button, modifier, point.toPoint())
    QTest.qWait(120)


def press(window, text):
    item = labelled(window, text)
    assert item.isEnabled(), f"{text!r} is disabled"
    click_at(window, item.mapToScene(QPointF(item.width() / 2, item.height() / 2)))


def drag(window, start, end, steps=12, modifier=Qt.NoModifier):
    QTest.mouseMove(window, start.toPoint())
    QTest.qWait(40)
    QTest.mousePress(window, Qt.LeftButton, modifier, start.toPoint())
    for i in range(1, steps + 1):
        QTest.mouseMove(window, (start + (end - start) * (i / steps)).toPoint())
        QTest.qWait(25)
    QTest.mouseRelease(window, Qt.LeftButton, modifier, end.toPoint())
    QTest.qWait(150)


def type_value(window, label, value):
    """Click a value row's field, type and press Enter."""
    row = next(i for i in items(window) if i.property("label") == label and i.isVisible())
    field = next(
        c for c in descendants(row) if c.metaObject().className().startswith("UiNumberField")
    )
    click_at(window, field.mapToScene(QPointF(field.width() / 2, field.height() / 2)))
    QTest.keyClick(window, Qt.Key_A, Qt.ControlModifier)
    for character in str(value):
        QTest.keyClick(window, character)
    QTest.keyClick(window, Qt.Key_Return)
    QTest.qWait(150)


def wait_idle(panel, seconds=60):
    for _ in range(int(seconds * 50)):
        QTest.qWait(20)
        if not panel.jobs.busy:
            QTest.qWait(100)
            return
    raise AssertionError("The editor stayed busy")


def capture(window, name):
    QTest.qWait(150)
    assert window.grabWindow().save(str(OUTPUT / (name + ".png")))


def project(window, point):
    viewport = named(window, "graphEditorViewport")
    result = QMetaObject.invokeMethod(
        viewport,
        "projectPoint",
        Qt.DirectConnection,
        Q_RETURN_ARG("QVariant"),
        Q_ARG("QVariant", float(point[0])),
        Q_ARG("QVariant", float(point[1])),
        Q_ARG("QVariant", float(point[2])),
    )
    return viewport.mapToScene(QPointF(result))


def record(step, **facts):
    LOG.append(dict(step=step, **facts))
    print(json.dumps(LOG[-1]), flush=True)


def editor_window():
    for _ in range(100):
        QTest.qWait(20)
        for window in QGuiApplication.topLevelWindows():
            if window.title().startswith("SCP graph editor") and window.isVisible():
                return window
    raise AssertionError("The editor window did not open")


def open_editor(main):
    QTest.qWait(300)
    named(main, "menuBarView")
    click_at(main, center(named(main, "menuBarView")))
    click_at(main, center(next(i for i in items(main) if i.objectName() == "graphEditorMenu")))
    window = editor_window()
    window.resize(1440, 900)
    window.requestActivate()
    assert QTest.qWaitForWindowActive(window), "The editor window did not become active"
    QTest.qWait(200)
    return window


def center(item):
    return item.mapToScene(QPointF(item.width() / 2, item.height() / 2))


def preparation(window, panel, mesh):
    panel.newFromMesh(QUrl.fromLocalFile(str(mesh)).toString(), 0.001, False)
    wait_idle(panel)
    state = panel.state
    assert state["stage"] == "Preparation" and state["preparation"]["closed"], state["error"]
    record(
        "new from mesh", faces=state["preparation"]["faces"], closed=state["preparation"]["closed"]
    )
    capture(window, "01-preparation")
    fit_plane(window, panel)


def fit_plane(window, panel):
    press(window, "Mirror")
    press(window, "Fit plane")
    wait_idle(panel)
    residual = panel.state["preparation"]["residual"]
    record("fit plane", residual_mm=residual)
    capture(window, "02-plane")
    plane_drag(window, panel)


def plane_drag(window, panel):
    """Drag the plane gizmo's free centre a little; the plane moves along its normal only."""
    before = panel.current.document.preparation.mirror.plane
    gizmo = named(window, "graphEditorGizmo")
    origin = project(window, panel.state["gizmo"]["center"])
    drag(window, origin, origin + QPointF(30, 18))
    after = panel.current.document.preparation.mirror.plane
    turned = np.abs(np.subtract(after.normal, before.normal)).max()
    assert after != before and turned < 1e-9, (after, before)
    shift = np.dot(np.subtract(after.point, before.point), after.normal)
    record("plane gizmo move", shifted_mm=1000 * float(shift))
    QTest.keyClick(window, Qt.Key_Z, Qt.ControlModifier)
    QTest.qWait(150)
    assert panel.current.document.preparation.mirror.plane == before
    record("undo plane move", restored=True, gizmo_visible=bool(gizmo.isVisible()))


def extraction(window, panel):
    press(window, "Mirror half")
    wait_idle(panel)
    assert panel.state["preparation"]["mirrorHalf"], panel.state["error"]
    record("mirror half", faces=panel.state["preparation"]["faces"])
    press(window, "Extract graph")
    wait_idle(panel)
    graph = panel.state["graph"]
    assert panel.state["stage"] == "Graph" and graph["available"], panel.state["error"]
    record(
        "extract", branches=graph["branches"], controls=graph["controls"], pruned=graph["pruned"]
    )
    capture(window, "03-graph")


def run(mesh):
    controller, warnings = open_controller(None), []
    engine = create_engine(controller, warnings)
    engine.warnings.connect(lambda errors: print("QML:", [e.toString() for e in errors]))
    try:
        exercise(open_editor(engine.rootObjects()[0]), controller.graph_editor, mesh)
        assert not warnings, warnings
    finally:
        controller.close()
        delete(engine)


def exercise(window, panel, mesh):
    import graph_editor_acceptance_graph as rest

    preparation(window, panel, mesh)
    extraction(window, panel)
    rest.exercise(window, panel, OUTPUT)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    QQuickStyle.setStyle("Basic")
    with native_runtime():
        app = profiler_application()
        run(Path(sys.argv[1]) if len(sys.argv) > 1 else MESH)
        delete(app)
    (OUTPUT / "steps.json").write_text(json.dumps(LOG, indent=1), encoding="utf-8")
    print(json.dumps(dict(graph_editor_acceptance=True, output=str(OUTPUT), steps=len(LOG))))


if __name__ == "__main__":
    import graph_editor_acceptance  # One module instance shared with the stage helpers.

    graph_editor_acceptance.main()
