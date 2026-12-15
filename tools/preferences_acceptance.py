"""Actual Preferences QML, persistence and routed-fiber dispatch without desktop input."""

import json
import os
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QMetaObject, Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from shiboken6 import delete
from tissue_editor_acceptance import settle
from ui_acceptance import click, find

from anthroforge.application.preferences import PreferenceStore
from anthroforge.desktop.app import create_engine
from anthroforge.desktop.controller import Controller
from anthroforge.desktop.qt_profiler import profiler_application
from anthroforge.desktop.runtime import native_runtime
from tests.routed_surface_scene import create

OUTPUT = Path(os.environ.get("AF_PREFERENCE_ACCEPTANCE", "build/preferences-023")).resolve()


def backend(controller, key):
    item = controller.session.document.object(key)
    assert item.result.status == "ready", item.result.error
    return controller.session.resources.paths[item.result.asset].diagnostics.backend


def choose(window, index, name="routingBackend"):
    combo = click(window, name)
    QTest.keyClick(window, Qt.Key.Key_Home)
    if index:
        QTest.keyClick(window, Qt.Key.Key_Down)
    QTest.keyClick(window, Qt.Key.Key_Return)
    QTest.qWait(100)
    assert combo.property("currentIndex") == index


def exercise(controller, window):
    objects = create(controller.session)
    controller.selection_view.select(objects["fibers"][0])
    settle(controller)
    before, history = controller.session.document, controller.session.history.cursor
    exercise_autosave(controller, window)
    click(window, "preferencesCategory2")
    choose(window, 1)
    execution_choices(controller, window)
    assert controller.session.document is before and controller.session.history.cursor == history
    assert backend(controller, objects["fibers"][0]) == "CUSTOM"
    assert window.grabWindow().save(str(OUTPUT / "preferences.png"))
    verify_dispatch(controller, window, objects)


def exercise_autosave(controller, window):
    assert QMetaObject.invokeMethod(find(window, "preferencesMenu"), "triggered")
    QTest.qWait(100)
    assert window.property("modalOpen")
    field = click(window, "autosaveMaxFilesValue")
    assert field.property("value") == 10
    QTest.keyClick(window, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClick(window, Qt.Key.Key_2)
    QTest.keyClick(window, Qt.Key.Key_Return)
    path = controller.session.preferences.path
    assert field.property("value") == PreferenceStore(path).value.autosave_max_files == 2


def conversion_choice(controller, window):
    control = find(window, "routingConversionPoints")
    assert control.property("currentIndex") == 0
    choose(window, 1, "routingConversionPoints")
    assert controller.session.preferences.value.routing_conversion_points == "ALL_POINTS"
    assert (
        PreferenceStore(controller.session.preferences.path).value.routing_conversion_points
        == "ALL_POINTS"
    )
    choose(window, 0, "routingConversionPoints")
    assert controller.session.preferences.value.routing_conversion_points == "ENDPOINTS"


def execution_choices(controller, window):
    conversion_choice(controller, window)
    assert find(window, "fiberPropagation").property("currentIndex") == 0
    choose(window, 1, "fiberPropagation")
    assert controller.session.preferences.value.fiber_propagation == "LOCAL_SURFACE"
    assert (
        PreferenceStore(controller.session.preferences.path).value.fiber_propagation
        == "LOCAL_SURFACE"
    )
    choose(window, 0, "fiberPropagation")
    assert controller.session.preferences.value.fiber_propagation == "SMOOTH_SHAPE"


def verify_dispatch(controller, window, objects):
    assert QMetaObject.invokeMethod(find(window, "preferencesDialog"), "close", Qt.DirectConnection)
    controller.session.command("evaluate")
    settle(controller)
    assert all(backend(controller, key) == "PIQP" for key in objects["fibers"])
    assert not controller.session.scheduler.errors, controller.session.scheduler.errors
    path = controller.session.preferences.path
    assert PreferenceStore(path).value.routing_backend == "PIQP"
    controller.project_view.newDocument()
    assert controller.session.preferences.value.routing_backend == "PIQP"
    report = dict(gui="offscreen", persisted=True, future_dispatch=True, fiber_backend="PIQP")
    (OUTPUT / "ui.json").write_text(json.dumps(report, indent=2))


def run(exercise_preferences):
    controller, warnings = Controller(), []
    controller.session.preferences = PreferenceStore(OUTPUT / "preferences.json")
    controller.session.preferences.update(routing_backend="CUSTOM", autosave_max_files=10)
    engine = create_engine(controller, warnings)
    try:
        window = engine.rootObjects()[0]
        QTest.qWait(350)
        exercise_preferences(controller, window)
        assert not warnings, warnings
    finally:
        controller.close()
        delete(engine)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    os.environ["ANTHROFORGE_PREFERENCES_PATH"] = str(OUTPUT / "desktop" / "preferences.json")
    QQuickStyle.setStyle("Basic")
    with native_runtime():
        app = profiler_application()
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/segoeui.ttf")
        app.setFont(QFont("Segoe UI"))
        try:
            run(exercise_autosave if "--autosave-only" in sys.argv[1:] else exercise)
            print("Preferences UI acceptance passed offscreen.")
        finally:
            delete(app)


if __name__ == "__main__":
    main()
