"""Pointer and keyboard acceptance for current Guide paint, curve and shortcut tools."""

from pathlib import Path

from PySide6.QtCore import QMetaObject, QPoint, QPointF, Qt
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from shiboken6 import delete
from ui_acceptance import click, find

from anthroforge.desktop.app import create_engine
from anthroforge.desktop.controller import Controller
from anthroforge.desktop.runtime import native_runtime

OUTPUT = Path("build/workbench-048")
SIZES = ((1440, 900), (1050, 680))


def settle(controller):
    controller.session.wait(120)
    controller.refresh()
    QTest.qWait(240)


def create_primitive(controller, name, shape, kind="BODY", position=(0, 0, 0)):
    session = controller.session
    parent = session.document.entities[0].id if session.document.entities else ""
    target = session.command("primitive.create", name=name, shape=shape, kind=kind, parent=parent)
    if any(position):
        session.command("scp.transform", entity=target, values=[*position, 0, 0, 0, 1, 1, 1])
    return target


def skeleton(controller):
    create_primitive(controller, "Spine", "CAPSULE", "SEGMENT_CHAIN", (0, 0.45, -0.28))
    create_primitive(controller, "Pelvis", "CAPSULE", position=(0, 0.02, -0.62))
    create_primitive(controller, "Lower ribs", "CYLINDER", position=(0, 0.01, -0.31))
    upper = create_primitive(controller, "Rib arch", "CYLINDER")
    settle(controller)
    return upper


def edit_name(window, object_name, name):
    field = find(window, object_name)
    assert field.isVisible(), object_name
    click(window, object_name)
    assert field.hasActiveFocus(), object_name
    field.setProperty("text", name)
    return field


def rename_previous(controller, window, upper):
    controller.selection_view.select(upper)
    QTest.qWait(120)
    edit_name(window, "entityName", "Upper ribs")
    pelvis = next(item.id for item in controller.session.document.entities if item.name == "Pelvis")
    controller.selection_view.select(pelvis)
    QTest.qWait(120)
    assert controller.session.document.entity(upper).name == "Upper ribs"
    assert controller.session.document.entity(pelvis).name == "Pelvis"
    controller.selection_view.select(upper)


def camera(window, distance=0.7):
    viewport = find(window, "viewport")
    viewport.forceActiveFocus()
    QTest.keyClick(window, Qt.Key_2)
    viewport.setProperty("distance", distance)
    QTest.qWait(300)
    return viewport


def in_view(viewport, x, y):
    center = viewport.mapToScene(QPointF(viewport.width() / 2, viewport.height() / 2)).toPoint()
    return center + QPoint(x, y)


def snapshot(window, name):
    QTest.qWait(120)
    assert window.grabWindow().save(str(OUTPUT / (name + ".png")))


def visible_objects(item, name):
    if item.objectName() == name and item.isVisible():
        yield item
    for child in item.childItems():
        yield from visible_objects(child, name)


def curve_controls(controller, window):
    viewport = camera(window, 3.0)
    toggle_curve_edit(window)
    assert controller.authoring.editing and controller.authoring.visible
    for width, height in SIZES:
        window.resize(width, height)
        QTest.qWait(300)
        at = select_visible_handle(controller, window, viewport)
        snapshot(window, f"curve-{width}")
    drag_visible_handle(controller, window, at)
    window.resize(*SIZES[0])
    click(window, "finishComponentEdit")


def toggle_curve_edit(window):
    button = next(visible_objects(window.contentItem(), "editPrimitive"))
    press(window, button)


def press(window, item, button=Qt.LeftButton):
    at = item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()
    QTest.mouseClick(window, button, pos=at)
    QTest.qWait(120)


def select_visible_handle(controller, window, viewport):
    handles = visible_objects(viewport, "curveEditHandle")
    handle = next(handle for handle in handles if handle.property("pointHandle"))
    assert handle.width() == 10
    at = handle.mapToScene(QPointF(handle.width() / 2, handle.height() / 2)).toPoint()
    QTest.mouseClick(window, Qt.LeftButton, pos=at)
    assert controller.authoring.selectedComponent.get("part") == "position"
    return at


def drag_visible_handle(controller, window, at):
    before = controller.session.document
    QTest.mousePress(window, Qt.LeftButton, pos=at)
    QTest.mouseMove(window, at + QPoint(22, 8), 50)
    QTest.mouseRelease(window, Qt.LeftButton, pos=at + QPoint(22, 8))
    settle(controller)
    assert controller.session.document.revision > before.revision
    controller.run("undo", {})
    settle(controller)


def begin_paint(controller, window):
    click(window, "guidePaintAction")
    action = find(window, "guidePaintStep")
    assert controller.drawing_tools.uses_guide
    assert action.property("text") == "Pick interior" and not action.isEnabled()
    return action


def cancel_checks(controller, window):
    session = controller.session
    for visibility in (False, True):
        session.command("workspace.update", show_scp_guide=visibility)
        before = session.document
        begin_paint(controller, window)
        QTest.keyClick(window, Qt.Key_Escape)
        QTest.qWait(120)
        assert not controller.drawing_tools.mode
        assert session.workspace.show_scp_guide is visibility and session.document is before
        assert find(window, "guidePaintAction").hasActiveFocus()


def paint(window, viewport, points):
    positions = [in_view(viewport, x, y) for x, y in points]
    QTest.mousePress(window, Qt.LeftButton, pos=positions[0])
    for point in positions[1:]:
        QTest.mouseMove(window, point, 25)
    QTest.mouseRelease(window, Qt.LeftButton, pos=positions[-1])


def outline(x):
    offsets = [(-66, -40), (-35, -40), (0, -40), (35, -40), (66, -40), (66, 0),
               (66, 40), (35, 40), (0, 40), (-35, 40), (-66, 40), (-66, 0), (-66, -40)]
    return [(x + dx, dy) for dx, dy in offsets]


def pick_interior(controller, window, viewport, x):
    click(window, "guidePaintStep")
    invalid = in_view(viewport, x, -180)
    QTest.mouseClick(window, Qt.LeftButton, pos=invalid)
    assert controller.drawing_tools.state["choosing_interior"]
    QTest.mouseClick(window, Qt.LeftButton, pos=in_view(viewport, x, 0))
    settle(controller)
    preview = controller.drawing_tools.state["guide"]
    assert preview["ready"], (preview, controller.message)


def reject_open_boundary(controller, window, viewport, x):
    action = begin_paint(controller, window)
    paint(window, viewport, outline(x)[:4])
    assert not action.isEnabled()
    click(window, "cancelGuideTool")


def create_tissue(controller, window, viewport, x, name):
    reject_open_boundary(controller, window, viewport, x)
    action = begin_paint(controller, window)
    paint(window, viewport, outline(x))
    assert action.isEnabled(), controller.drawing_tools.state
    pick_interior(controller, window, viewport, x)
    snapshot(window, name + "-preview")
    click(window, "guidePaintStep")
    settle(controller)
    assert controller.selection_view.selectedData.get("is_tissue")
    QTest.qWait(120)
    edit_name(window, "tissueName", name)
    QTest.keyClick(window, Qt.Key_Return)
    return controller.selection


def create_property_shortcut(controller, window, name, label):
    control = next(visible_objects(window.contentItem(), name))
    press(window, control, Qt.RightButton)
    choice = next(visible_objects(window.contentItem(), "addDriverFromProperty"))
    press(window, choice)
    field = edit_name(window, "shortcutLabel", label)
    QTest.keyClick(window, Qt.Key_Return)
    session = controller.session
    key = controller.shortcut_panel.editor.key
    assert key
    assert session.command("driver.inspect", driver=key)["label"] == label, field.property("text")
    return key


def width_shortcut(controller, window, upper):
    controller.selection_view.select(upper)
    QTest.qWait(120)
    click(window, "allProperties")
    click(window, "menuItemTransform")
    section = find(window, "transformSection")
    section.setProperty("expanded", True)
    scroll_to(window, "transform6")
    return create_property_shortcut(controller, window, "transform6", "Shoulder width")


def scroll_to(window, name):
    node = next(visible_objects(window.contentItem(), name))
    panel = find(window, "inspector").property("contentItem")
    top = node.mapToItem(panel.property("contentItem"), QPointF(0, 0)).y()
    panel.setProperty("contentY", max(0, top - 100))
    QTest.qWait(120)


def fullness_shortcut(controller, window, left, right):
    session = controller.session
    inflation = ["parts", "@main", "a", "inflation", "amount"]
    for key in (left, right):
        session.command("property.set", reference=dict(target=key, path=inflation), value=0.02)
    settle(controller)
    controller.selection_view.select(left)
    QTest.qWait(120)
    full = create_property_shortcut(
        controller, window, "tissueInflationAmountValue", "Pectoral fullness"
    )
    link_right_tissue(controller, window, full, right, inflation)
    settle(controller)
    return full


def link_right_tissue(controller, window, key, target, path):
    click(window, "addShortcutTarget")
    query = find(window, "shortcutTargetSearch")
    editor = controller.shortcut_panel.editor
    query.setProperty("text", "Pectoral Right amount")
    QTest.qWait(120)
    row = next(row for row in editor.targets.rows if row["reference"]["target"] == target
               and tuple(row["reference"]["path"]) == tuple(path))
    query.setProperty("text", row["label"])
    QTest.qWait(120)
    assert editor.targets.rows[0]["reference"] == row["reference"]
    QTest.keyClick(window, Qt.Key_Return)
    assert len(controller.session.command("driver.inspect", driver=key)["formulas"]) == 2


def apply_shortcut(window, key, text):
    field = click(window, "shortcutValue" + key + ":0")
    assert QMetaObject.invokeMethod(field, "beginText")
    field.setProperty("text", text)
    assert QMetaObject.invokeMethod(field, "commitText")


def proportions(controller, window, upper, left, right):
    width = width_shortcut(controller, window, upper)
    full = fullness_shortcut(controller, window, left, right)
    show_all_shortcuts(controller, window)
    apply_shortcut(window, full, "0.08")
    settle(controller)
    assert_published(controller.session.document, left, right)
    apply_shortcut(window, width, "1.35")
    settle(controller)
    assert controller.session.document.entity(upper).matrix[0] == 1.35
    capture_proportions(controller, window)
    verify_roundtrip(controller, upper, left, right)


def capture_proportions(controller, window):
    controller.run("workspace.update", {"show_scp_guide": False, "skin_display": "NONE"})
    viewport = camera(window, 2.7)
    snapshot(window, "torso-shortcuts")
    viewport.forceActiveFocus()
    QTest.keyClick(window, Qt.Key_1)
    viewport.setProperty("distance", 2.7)
    snapshot(window, "torso-side")


def show_all_shortcuts(controller, window):
    controller.shortcut_panel.editor.select("")
    click(window, "openModelControls")
    find(window, "shortcutPanel").setProperty("allObjects", True)
    QTest.qWait(120)


def verify_roundtrip(controller, upper, left, right):
    from anthroforge.application import storage

    session = controller.session
    controller.run("undo", {})
    settle(controller)
    assert session.document.entity(upper).matrix[0] == 1
    controller.run("redo", {})
    settle(controller)
    file = OUTPUT / "torso.anthroforge"
    session.command("save", path=str(file.resolve()), blocked_policy="wait")
    document, _ = storage.read_package(file, session.engine)
    assert document.entity(upper).matrix[0] == 1.35
    assert_published(document, left, right)


def assert_published(document, *tissues):
    for tissue in tissues:
        item = document.object(tissue)
        assert item.result.status == "ready" and item.result.asset, item.result.error
        assert item.parts[0].a.inflation.amount == 0.08


def exercise(controller, window):
    upper = skeleton(controller)
    rename_previous(controller, window, upper)
    curve_controls(controller, window)
    viewport = camera(window)
    click(window, "stageVCP")
    click(window, "openGuideLayers")
    cancel_checks(controller, window)
    left = create_tissue(controller, window, viewport, -112, "Pectoral Left")
    click(window, "openGuideLayers")
    right = create_tissue(controller, window, viewport, 112, "Pectoral Right")
    proportions(controller, window, upper, left, right)
    geodesic_fiber(controller, window, left)
    verify_stage_lists(controller, window)
    verify_tissue_default(controller, window, left)


def verify_tissue_default(controller, window, tissue):
    controller.selection_view.select(tissue)
    QTest.qWait(120)
    assert find(window, "allProperties").property("text") == "Shape"
    assert find(window, "tissueInflationAmount").isVisible()


def verify_stage_lists(controller, window):
    rows = controller.selection_view.treeRows
    tissues = sum(bool(row.get("is_tissue")) for row in rows)
    references = {row["id"]: row["owners"] for row in controller.scene_projection.browser_objects}
    for tissue in (row for row in rows if row.get("is_tissue")):
        source = controller.session.document.object(tissue["id"]).source
        assert tissue["id"] in references[source]
    for stage, expected in (("stageSCP", len(rows) - tissues), ("stageVCP", tissues)):
        click(window, stage)
        browser = find(window, "objectBrowser")
        assert browser.isVisible() and find(window, "hierarchy").isVisible()
        assert len(browser.property("anatomy").toVariant()) == expected


def geodesic_fiber(controller, window, tissue):
    session = controller.session
    membrane = session.document.object(session.document.object(tissue).source)
    boundary = session.document.object(membrane.curves[0].curve)
    corners = [dict(position=p.position) for p in boundary.points[:3]]
    curve = session.command("curve.create", engine="GEODESIC", points=corners)
    settle(controller)
    controller.selection_view.select(curve)
    QTest.qWait(120)
    assert controller.selection_view.tissueAction.get("route") == "FIBER"
    click(window, "createFiberFromGuide")
    settle(controller)
    assert controller.selection_view.selectedData.get("kind") == "FIBER"


def run(application):
    controller, warnings = Controller(), []
    engine = create_engine(controller, warnings)
    assert engine.rootObjects(), warnings
    try:
        window = engine.rootObjects()[0]
        window.resize(*SIZES[0])
        QTest.qWait(450)
        exercise(controller, window)
        assert not warnings, warnings
    finally:
        controller.close()
        delete(engine)
        application.processEvents()


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with native_runtime():
        app = QGuiApplication([])
        QQuickStyle.setStyle("Basic")
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/segoeui.ttf")
        app.setFont(QFont("Segoe UI", 10))
        run(app)


if __name__ == "__main__":
    main()
