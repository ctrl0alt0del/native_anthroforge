"""Run the desktop app with the graph editor, close its windows in one order and report whether
Qt's event loop ends: `python -m tests.desktop_quit_probe <order>`. Each run needs its own
QGuiApplication and a running event loop, because Qt quits only from inside `exec`. Prints one
JSON line; exit code 0 means the application quit by itself."""

import json
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QPointF, Qt, QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest

from anthroforge.desktop.app import create_engine, open_controller
from anthroforge.desktop.runtime import native_runtime

STUCK = 3  # Exit code when the windows are closed but the application keeps running.


def editor_window():
    for _ in range(200):
        QTest.qWait(20)
        for window in QGuiApplication.topLevelWindows():
            if window.title().startswith("SCP graph editor") and window.isVisible():
                return window
    raise AssertionError("The editor window did not open.")


def press(window, text):
    """Click the visible control showing text, in the window or its popups."""
    overlay = window.property("overlay")
    found = window.findChildren(QQuickItem) + (overlay.findChildren(QQuickItem) if overlay else [])
    item = next(i for i in found if i.property("text") == text and i.isVisible())
    centre = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
    QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, centre.toPoint())
    QTest.qWait(200)


def make_dirty(controller):
    """Import a small closed mesh, so the editor holds unsaved work."""
    from anthroforge.native.mesh import GeometryEngine
    from tests.test_graph_mirroring import _bone
    from tests.test_graph_preparation import _stl

    path = Path(tempfile.mkdtemp()) / "bone.stl"
    vertices, triangles = _bone(GeometryEngine())
    _stl(path, vertices[triangles])
    editor = controller.graph_editor
    editor.newFromMesh(QUrl.fromLocalFile(str(path)).toString(), 1.0, False)
    while editor.jobs.busy:
        QTest.qWait(20)
    assert editor.state["dirty"], editor.state


def close_windows(controller, main, order):
    """main-first, editor-first, reopen (close the editor, open it again, then close both), or
    unsaved (main first, then the editor with unsaved work, answered with Discard)."""
    controller.graph_editor.setOpen(True)
    editor = reopened(controller, editor_window()) if order == "reopen" else editor_window()
    if order == "unsaved":
        make_dirty(controller)
    first, second = (editor, main) if order in ("editor-first", "reopen") else (main, editor)
    first.close()
    QTest.qWait(200)
    second.close()
    if order == "unsaved":
        QTest.qWait(500)  # Let the unsaved-changes dialog finish opening.
        press(editor, "Discard")


def reopened(controller, editor):
    editor.close()
    QTest.qWait(200)
    controller.graph_editor.setOpen(True)
    return editor_window()


def run(app, order):
    controller, warnings = open_controller(None), []
    app.aboutToQuit.connect(controller.close)
    engine = create_engine(controller, warnings)
    main, result = engine.rootObjects()[0], dict(order=order, warnings=warnings)

    def stuck():
        result["visible"] = [w.title() for w in app.topLevelWindows() if w.isVisible()]
        app.exit(STUCK)

    QTimer.singleShot(300, lambda: close_windows(controller, main, order))
    QTimer.singleShot(30000, stuck)
    result["exit"] = app.exec()
    print(json.dumps(result))
    return result["exit"]


if __name__ == "__main__":
    QQuickStyle.setStyle("Basic")
    with native_runtime():
        sys.exit(run(QGuiApplication(sys.argv), sys.argv[1]))
