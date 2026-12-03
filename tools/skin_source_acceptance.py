"""Exercise the actual point-tissue draft controls; numerical qualification is separate."""

import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QPointF, Qt
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from shiboken6 import delete
from skin_foundation_acceptance import configure_native
from ui_acceptance import click

from anthroforge.application import worker_memory
from anthroforge.desktop.app import create_engine
from anthroforge.desktop.controller import Controller
from anthroforge.desktop.qt_profiler import profiler_application
from anthroforge.desktop.runtime import native_runtime
from tests.test_tissue_routing import radial

OUTPUT = Path(os.environ.get("AF_SKIN_OUTPUT", "build/skin-source-ui")).resolve()


def controls(controller, window):
    _, tissue = radial(controller.session)
    controller.refresh()
    controller.selection_view.select(tissue)
    controller.refresh()
    click(window, "skinTab")
    title = "Draft skin · " + controller.session.document.object(tissue).name
    click_visible(window, title + "Toggle")
    QTest.qWait(100)
    select_mode(controller, window, tissue)
    assert window.grabWindow().save(str(OUTPUT / "point-draft-controls.png"))


def select_mode(controller, window, tissue):
    combo = visible_control(window, "scpSkinMode")
    assert combo.isVisible() and combo.property("count") == 3
    combo.forceActiveFocus()
    QTest.keyClick(window, Qt.Key.Key_End)
    QTest.qWait(150)
    report = controller.session.command("skin.contributor.inspect", owner=tissue)
    assert report["settings"]["build_mode"] == "FILL", report
    controller.run("undo", {})
    QTest.qWait(150)
    assert combo.property("currentIndex") == 0


def visible_control(window, name):
    pending = [window.contentItem()]
    while pending:
        item = pending.pop()
        if item.objectName() == name and item.isVisible():
            return item
        pending.extend(item.childItems())
    raise AssertionError("Missing visible control: " + name)


def click_visible(window, name):
    item = visible_control(window, name)
    point = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
    QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=point.toPoint())
    QTest.qWait(80)


def exercise(application):
    controller, warnings = Controller(), []
    engine = create_engine(controller, warnings)
    try:
        assert engine.rootObjects(), warnings
        window = engine.rootObjects()[0]
        window.resize(1280, 1200)
        QTest.qWait(100)
        controls(controller, window)
        assert not warnings, warnings
    finally:
        controller.close()
        delete(engine)
        application.processEvents()


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    configure_native()
    (OUTPUT / "preferences.json").unlink(missing_ok=True)
    os.environ["ANTHROFORGE_PREFERENCES_PATH"] = str(OUTPUT / "preferences.json")
    worker_memory.budget = lambda: 64 * 1024**2
    QQuickStyle.setStyle("Basic")
    with native_runtime():
        exercise(profiler_application())
    print("Point-tissue draft controls passed: real QML selection, shared command and undo.")


if __name__ == "__main__":
    main()
