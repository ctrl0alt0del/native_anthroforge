"""Exercise the actual drawing surface, mouse events and primary actions."""

from dataclasses import replace
from pathlib import Path
from time import sleep

from acceptance_support import settle
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from shiboken6 import delete
from ui_acceptance import find
from ui_polish_acceptance import descendants
from workbench_layout_acceptance import check_icons, commands, press

from anthroforge.desktop.app import create_engine
from anthroforge.desktop.controller import Controller
from anthroforge.desktop.qt_profiler import profiler_application
from anthroforge.desktop.runtime import native_runtime


def stale_layer(session, key):
    # Start with a saved guide in manual mode, without requesting a final skin.
    session.command("update_mode", mode="MANUAL")
    session.replace_document(skin=replace(session.document.skin, update_mode="FINAL"))
    session.command("scp.transform", entity=key, values=[0.02, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait()
    layer = session.command("guide.inspect")["layers"][0]
    assert layer["asset"] and not layer["current"] and layer["state"] == "waiting", layer


def scene(controller):
    from acceptance_support import graph_subject

    session = controller.session
    session.command("guide.configure", values={"root_vertices": 1602})
    key = graph_subject(session, fixture="box")
    job = session.command("guide.layer.build", layer="root")
    session.wait()
    assert session.scheduler.registry.by_id[job].state == "succeeded"
    stale_layer(session, key)
    controller.refresh()
    settle(controller)
    controller.selection_view.select(key)
    controller.viewport_view.frameSelection()
    QTest.qWait(350)


def drag(window, pointer, vertical=False, controller=None):
    def position(x):
        u, v = (0.5, x) if vertical else (x, 0.5)
        return pointer.mapToScene(QPointF(pointer.width() * u, pointer.height() * v)).toPoint()

    QTest.mousePress(window, Qt.LeftButton, pos=position(0.44))
    assert find(window, "muscleBrushCursor").isVisible()
    for step in range(1, 17):
        QTest.mouseMove(window, position(0.44 + step * 0.0075), 12)
    if controller:
        inspect_preview(controller, window)
    QTest.mouseRelease(window, Qt.LeftButton, pos=position(0.56))


def inspect_preview(controller, window):
    tool = controller.drawing_tools.muscle
    for _ in range(100):
        QTest.qWait(20)
        if tool.scene.snapshot and not controller.render_model.pending:
            break
    assert tool.scene.snapshot and tool.scene.snapshot is tool.service.preview.ribbon
    assert tool.tool.painting and not tool.service.current().strokes
    assert all(not row["surface_pickable"] for row in tool.scene.records)
    assert len(tool.scene.meshes) >= 4
    screenshot(window, "live-ribbon")


def screenshot(window, name):
    directory = Path("build/muscle-paint")
    directory.mkdir(exist_ok=True, parents=True)
    assert window.grabWindow().save(str(directory / (name + ".png")))


def settle_paint(controller):
    for _ in range(300):
        QTest.qWait(10)
        if not controller.drawing_tools.muscle.receipt.get("pending"):
            settle(controller)
            return
        sleep(.005)  # Allow worker Python to run between Qt event batches.
    raise AssertionError("Muscle Paint is still showing a pending job.")


def check_context_bar(window, generated=False):
    bar = find(window, "activeToolStrip")
    actions = {"Update Membrane", "Create Tissue"} if generated else {"Generate Membrane"}
    assert commands(bar) == actions | {"Exit Muscle Paint"}, commands(bar)
    check_icons(bar)
    assert not any(i.isVisible() and i.inherits("QQuickText") for i in descendants(bar))
    assert bar.height() < 54
    summary = find(window, "musclePaintSummary")
    assert summary.isVisible() and "Layer 0" in summary.property("text")


def check_root_positions(controller, window):
    view = find(window, "viewport")
    centers = []
    for row in controller.session.muscle_paint.status()["roots"]:
        item = find(window, f"muscleRoot_{row['index']}_{row['choice']}")
        assert item.isVisible() and item.isEnabled()
        center = item.mapToItem(view, QPointF(item.width() / 2, item.height() / 2))
        expected = view.projectPoint(*map(float, row["position"]))
        assert view.contains(center), (center, expected)
        assert (center - expected).manhattanLength() < 1, (center, expected)
        centers.append(center)
    assert len(centers) == 2 and centers[0] != centers[1], centers


def check_root_orbit(controller, window):
    view = find(window, "viewport")
    center = view.mapToScene(QPointF(view.width() / 2, view.height() / 2)).toPoint()
    turned = center + QPoint(37, 16)
    QTest.mousePress(window, Qt.MiddleButton, pos=center)
    for point in (turned, center):
        before = view.property("cameraTransform")
        QTest.mouseMove(window, point, 45)
        QTest.qWait(120)
        assert view.property("cameraTransform") != before
        check_root_positions(controller, window)
    QTest.mouseRelease(window, Qt.MiddleButton, pos=center)


def check_root_views(controller, window):
    view = find(window, "viewport")
    distance, size = view.property("distance"), window.size()
    check_root_positions(controller, window)
    window.resize(size.width() - 140, size.height() - 85)
    QTest.qWait(200)
    check_root_positions(controller, window)
    view.setProperty("distance", distance * 0.8)
    QTest.qWait(180)
    check_root_positions(controller, window)
    view.setProperty("distance", distance)
    window.resize(size)
    QTest.qWait(200)
    check_root_positions(controller, window)


def check_root_choice(controller, window, choice):
    session = controller.session
    press(window, f"muscleRoot_1_{choice}")
    settle(controller)
    choices = session.muscle_paint.status()["roots"]
    assert [row["choice"] for row in choices if row["selected"]] == [choice]
    assert find(window, "fitPaintedMembrane").isEnabled()
    session.command("undo")
    settle(controller)
    assert not find(window, "fitPaintedMembrane").isEnabled()


def choose_root(controller, window):
    session = controller.session
    drag(window, find(window, "drawingPointer"), vertical=True)
    settle_paint(controller)
    assert not find(window, "fitPaintedMembrane").isEnabled()
    assert "root" in find(window, "musclePaintFeedback").property("text")
    screenshot(window, "roots")
    check_root_views(controller, window)
    check_root_orbit(controller, window)
    for choice in (0, 1):
        check_root_choice(controller, window, choice)
    session.command("undo")
    settle(controller)
    assert len(session.muscle_paint.current().strokes) == 1


def hover(window, cursor, u=0.5, v=0.5):
    view = find(window, "viewport")
    point = view.mapToScene(QPointF(view.width() * u, view.height() * v)).toPoint()
    QTest.mouseMove(window, point)
    QTest.qWait(120)
    center = cursor.mapToScene(QPointF(cursor.width() / 2, cursor.height() / 2))
    assert (center - QPointF(point)).manhattanLength() < 1
    assert cursor.isVisible() and cursor.width() == cursor.height() > 0
    assert window.cursor().shape() == Qt.BlankCursor
    return cursor.width()


def zoom(window, ring):
    view = find(window, "viewport")
    distance = view.property("distance")
    initial = hover(window, ring)
    view.setProperty("distance", distance * 0.75)
    QTest.qWait(180)
    assert ring.width() > initial
    view.setProperty("orthographic", True)
    QTest.qWait(180)
    size = hover(window, ring)
    view.setProperty("distance", distance)
    QTest.qWait(180)
    assert abs(ring.width() / size - 0.75) < 0.001
    view.setProperty("orthographic", False)
    QTest.qWait(180)


def enter_number(window, name, value):
    press(window, name)
    for char in value:
        QTest.keyClick(window, ord(char))
    QTest.keyClick(window, Qt.Key_Return)
    QTest.qWait(120)


def check_brush(controller, window):
    ring = find(window, "muscleBrushCursor")
    assert find(window, "muscleBrushWidthValue").isVisible()
    enter_number(window, "muscleBrushWidthValue", "0.08")
    initial = hover(window, ring)
    assert controller.drawing_tools.hover
    enter_number(window, "muscleBrushWidthValue", "0.16")
    assert not ring.isVisible()
    assert abs(hover(window, ring) / initial - 2) < 0.001
    assert not find(window, "placementPreview").isVisible()
    screenshot(window, "brush")
    zoom(window, ring)
    hover(window, ring, 0.12, 0.3)
    assert not controller.drawing_tools.hover


def resize_rail(window, width):
    pane = find(window, "navigationPane")
    start = pane.mapToScene(QPointF(pane.width() + 2, 90)).toPoint()
    delta = width - pane.width()
    QTest.mousePress(window, Qt.LeftButton, pos=start)
    for fraction in (0.25, 0.6, 1.0):
        point = QPointF(start.x() + delta * fraction, start.y()).toPoint()
        QTest.mouseMove(window, point, 45)
    QTest.mouseRelease(window, Qt.LeftButton, pos=point)
    QTest.qWait(150)
    assert abs(width - pane.width()) <= 1


def narrow_layout(window):
    pane = find(window, "guidingSurfacePane")
    original = find(window, "navigationPane").width()
    window.resize(1050, 680)
    QTest.qWait(220)
    resize_rail(window, 202)
    field = find(window, "muscleBrushWidthValue")
    corner = field.mapToItem(pane, QPointF(field.width(), field.height()))
    assert field.isVisible() and 0 < corner.x() <= pane.width() and 0 < corner.y() <= pane.height()
    hover(window, find(window, "muscleBrushCursor"))
    check_context_bar(window)
    screenshot(window, "brush-narrow")
    window.resize(1440, 900)
    QTest.qWait(200)
    resize_rail(window, original)


def check_paintings(controller, window):
    previous = controller.session.muscle_paint.active
    press(window, "paintModePaintings")
    press(window, "musclePaintingName")
    QTest.keyClick(window, Qt.Key_P)
    QTest.keyClick(window, Qt.Key_Return)
    QTest.qWait(140)
    assert controller.session.muscle_paint.active != previous
    press(window, "paintModePaintings")
    press(window, "discardMusclePainting")
    press(window, "musclePaintings")
    QTest.keyClick(window, Qt.Key_Home)
    QTest.keyClick(window, Qt.Key_Return)
    QTest.qWait(150)
    assert controller.session.muscle_paint.active == previous


def check_modes(controller, window):
    ring = find(window, "muscleBrushCursor")
    size = hover(window, ring)
    for index, mode in enumerate(("directional", "add", "erase", "clearance")):
        press(window, "muscleBrushMode")
        QTest.keyClick(window, Qt.Key_Home)
        for _ in range(index):
            QTest.keyClick(window, Qt.Key_Down)
        QTest.keyClick(window, Qt.Key_Return)
        QTest.qWait(100)
        assert controller.drawing_tools.muscle.options["mode"] == mode
        assert abs(hover(window, ring) - size) < 0.01
        assert find(window, "muscleClearance").isVisible() == (index == 3)
    controller.drawing_tools.muscleAction("setting", dict(mode="directional"))


def await_brush(controller):
    for _ in range(300):
        QTest.qWait(100)
        if controller.drawing_tools.mode == "MUSCLE_PAINT":
            return
        entry = controller.drawing_tools.state["muscle_entry"]
        assert entry["pending"], entry["error"] or controller.message
    raise AssertionError("The brush did not open after building the drawing layer.")


def open_from_waiting(controller, window):
    session = controller.session
    press(window, "stageVCP")
    press(window, "openGuideLayers")
    screenshot(window, "waiting")
    press(window, "musclePaintAction")
    await_brush(controller)
    assert session.command("guide.inspect")["layers"][0]["current"]
    assert find(window, "muscleBrushWidthValue").isVisible()
    session.command("skin.update_mode", mode="DRAFT")
    session.command("update_mode", mode="LIVE")
    settle(controller)


def prepare_brush(controller, window):
    open_from_waiting(controller, window)
    check_brush(controller, window)
    check_modes(controller, window)
    narrow_layout(window)
    check_paintings(controller, window)
    press(window, "paintModeMembrane fit")
    press(window, "muscleAutoCount")
    assert controller.drawing_tools.muscle.options["count"] == 4
    press(window, "paintModeBrush")


def weight_cursor(controller, window):
    assert not find(window, "muscleBrushCursor").isVisible()
    session = controller.session
    session.command("tissue.field.create", target=controller.selection, name="paint", domain="REST")
    session.wait()
    controller.refresh()
    controller.tissue_painting.begin("paint")
    ring = find(window, "tissueBrushCursor")
    assert hover(window, ring) == controller.tissue_painting.radius * 2
    controller.tissue_painting.setting("radius", 25)
    assert hover(window, ring, 0.47) == 50
    controller.tissue_painting.cancel()
    assert not ring.isVisible()


def check_cancel(controller, window):
    action = find(window, "fitPaintedMembrane")
    center = action.mapToScene(QPointF(action.width() / 2, action.height() / 2)).toPoint()
    QTest.mouseClick(window, Qt.LeftButton, pos=center)
    assert action.property("text") == "Cancel work"
    assert action.property("glyph") == "stop" and action.isEnabled()
    QTest.mouseClick(window, Qt.LeftButton, pos=center)
    settle_paint(controller)
    assert not controller.session.muscle_paint.current().membrane
    check_context_bar(window)


def first_stroke(controller, window):
    drag(window, find(window, "drawingPointer"), controller=controller)
    settle_paint(controller)
    tool = controller.drawing_tools.muscle
    assert tool.scene.snapshot is tool.service.current().ribbon
    check_context_bar(window)
    screenshot(window, "stroke")
    assert controller.session.muscle_paint.current().strokes, controller.message


def paint(controller, window):
    scene(controller)
    prepare_brush(controller, window)
    first_stroke(controller, window)
    choose_root(controller, window)
    check_cancel(controller, window)
    press(window, "fitPaintedMembrane")
    settle_paint(controller)
    check_context_bar(window, generated=True)
    hover(window, find(window, "muscleBrushCursor"))
    screenshot(window, "generated")


def update_membrane(controller, window):
    state = controller.session.muscle_paint.status()
    assert state["count"] == 4, (state, controller.message)
    assert controller.selection == state["membrane"]
    press(window, "paintModeMembrane fit")
    screenshot(window, "fit")
    enter_number(window, "muscleFiberCountValue", "3")
    action = find(window, "fitPaintedMembrane")
    action.forceActiveFocus(Qt.TabFocusReason)
    QTest.qWait(120)
    assert action.hasActiveFocus()
    screenshot(window, "update-focus")
    QTest.keyClick(window, Qt.Key_Space)
    settle_paint(controller)
    assert controller.session.muscle_paint.status()["count"] == 3


def resume_painting(controller, window):
    service = controller.session.muscle_paint
    draft = service.current()
    ring = find(window, "muscleBrushCursor")
    press(window, "exitMusclePaint")
    view = find(window, "viewport")
    center = view.mapToScene(QPointF(view.width() / 2, view.height() / 2)).toPoint()
    QTest.mouseMove(window, center)
    QTest.qWait(100)
    assert not ring.isVisible() and window.cursor().shape() != Qt.BlankCursor
    press(window, "musclePaintAction")
    assert service.current() == draft
    hover(window, ring)


def create_tissue(controller, window):
    press(window, "createPaintedTissue")
    assert not controller.session.muscle_paint.drafts
    controller.session.wait()
    settle(controller)
    screenshot(window, "tissue")
    assert controller.session.command("guide.inspect")["layers"][1]["current"]


def scenario(controller, window):
    paint(controller, window)
    update_membrane(controller, window)
    resume_painting(controller, window)
    create_tissue(controller, window)
    weight_cursor(controller, window)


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
