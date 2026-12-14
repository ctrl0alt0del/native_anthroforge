"""Exercise the actual drawing surface, mouse events and primary actions."""

from pathlib import Path

from acceptance_support import settle
from PySide6.QtCore import QPointF, Qt
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from shiboken6 import delete
from ui_acceptance import find
from workbench_layout_acceptance import press

from anthroforge.desktop.app import create_engine
from anthroforge.desktop.controller import Controller
from anthroforge.desktop.qt_profiler import profiler_application
from anthroforge.desktop.runtime import native_runtime


def scene(controller):
    from acceptance_support import graph_subject

    session = controller.session
    session.command("guide.configure", values={"root_vertices": 1602})
    key = graph_subject(session, fixture="box")
    job = session.command("guide.layer.build", layer="root")
    session.wait()
    status = session.scheduler.registry.by_id[job]
    assert session.document.guiding_surface.drawing.stage.asset, status.error
    controller.refresh()
    settle(controller)
    controller.selection_view.select(key)
    controller.viewport_view.frameSelection()
    QTest.qWait(350)


def drag(window, pointer, vertical=False):
    def position(x):
        u, v = (0.5, x) if vertical else (x, 0.5)
        return pointer.mapToScene(QPointF(pointer.width() * u, pointer.height() * v)).toPoint()

    QTest.mousePress(window, Qt.LeftButton, pos=position(0.44))
    for step in range(1, 17):
        QTest.mouseMove(window, position(0.44 + step * 0.0075), 12)
    QTest.mouseRelease(window, Qt.LeftButton, pos=position(0.56))


def screenshot(window, name):
    directory = Path("build/muscle-paint")
    directory.mkdir(exist_ok=True, parents=True)
    assert window.grabWindow().save(str(directory / (name + ".png")))


def settle_paint(controller):
    settle(controller)
    for _ in range(100):
        if not controller.drawing_tools.muscle.receipt.get("pending"):
            return
        QTest.qWait(20)
    raise AssertionError("Muscle Paint is still showing a pending job.")


def choose_root(controller, window):
    session = controller.session
    drag(window, find(window, "drawingPointer"), vertical=True)
    settle_paint(controller)
    state = session.muscle_paint.status()
    assert len(state["roots"]) == 2, (state, controller.message)
    screenshot(window, "roots")
    press(window, "muscleRoot_1_1")
    settle(controller)
    assert session.muscle_paint.status()["roots"][1]["selected"]
    session.command("undo")
    session.command("undo")
    settle(controller)
    assert len(session.muscle_paint.current().strokes) == 1


def paint(controller, window):
    scene(controller)
    press(window, "stageVCP")
    press(window, "openGuideLayers")
    press(window, "musclePaintAction")
    controller.drawing_tools.muscleAction("setting", dict(width=0.16, count=4))
    drag(window, find(window, "drawingPointer"))
    settle_paint(controller)
    state = controller.session.muscle_paint.status()
    screenshot(window, "stroke")
    assert state["paintings"][0]["strokes"], (state, controller.message)
    choose_root(controller, window)
    press(window, "fitPaintedMembrane")
    settle(controller)
    screenshot(window, "generated")


def scenario(controller, window):
    paint(controller, window)
    state = controller.session.muscle_paint.status()
    assert state["count"] == 4, (state, controller.message)
    assert controller.selection == state["membrane"]
    controller.drawing_tools.muscleAction("setting", dict(count=3))
    press(window, "fitPaintedMembrane")
    settle(controller)
    assert controller.session.muscle_paint.status()["count"] == 3
    press(window, "createPaintedTissue")
    assert not controller.session.muscle_paint.drafts
    controller.session.wait()
    settle(controller)
    screenshot(window, "tissue")
    assert controller.session.command("guide.inspect")["layers"][1]["current"]


def main():
    QQuickStyle.setStyle("Basic")
    with native_runtime():
        app = profiler_application()
        controller, warnings = Controller(), []
        engine = create_engine(controller, warnings)
        try:
            scenario(controller, engine.rootObjects()[0])
            assert not warnings, warnings
        finally:
            controller.close()
            delete(engine)
            delete(app)


if __name__ == "__main__":
    main()
