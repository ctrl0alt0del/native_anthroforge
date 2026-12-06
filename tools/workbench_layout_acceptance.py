"""Exercise selection, disclosure and the single-row editor in the native QML workbench."""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from scp_split_acceptance import settle
from shiboken6 import delete
from ui_acceptance import find
from ui_polish_acceptance import descendants

from anthroforge.desktop.app import create_engine
from anthroforge.desktop.controller import Controller
from anthroforge.desktop.qt_profiler import profiler_application
from anthroforge.desktop.runtime import native_runtime


def press(window, name):
    items = descendants(window.contentItem())
    item = next(i for i in items if i.objectName() == name and i.isVisible())
    assert item.isEnabled(), name
    center = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
    QTest.mouseClick(window, Qt.LeftButton, pos=center.toPoint())
    QTest.qWait(90)


def commands(panel):
    return {
        item.property("text")
        for item in descendants(panel)
        if item.isVisible() and item.property("flatStyle") is not None
    }


def body_and_guide(controller):
    parent = controller.run("scp.empty", {"name": "Torso"})
    bone = controller.run("primitive.create", dict(parent=parent, kind="BODY", name="Clavicle"))
    settle(controller)
    return bone, controller.session.document.entity(bone).primitive.curves[0].curve


def check_properties(window):
    assert find(window, "allProperties").property("text") == "Curve settings"
    assert find(window, "inspector").property("detailed")
    press(window, "allProperties")
    press(window, "menuItemTransform")
    assert find(window, "allProperties").property("text") == "Transform"
    assert find(window, "pinnedOverview").isVisible()
    press(window, "allProperties")
    press(window, "menuItemBindings")
    assert find(window, "Used byToggle").isVisible()
    press(window, "showEssentials")


def check_icons(panel):
    tools = [item for item in descendants(panel)
             if item.isVisible() and item.property("flatStyle") is not None]
    for tool in tools:
        assert tool.property("glyph") and tool.property("text")
        assert not any(child.isVisible() and child.inherits("QQuickText")
                       for child in descendants(tool.property("contentItem")))


def check_point_row(window, panel):
    press(window, "editPrimitive")
    for width in (1050, 1440):
        window.resize(width, 680)
        QTest.qWait(100)
        assert {"Insert point", "Split", "Finish editing"} <= commands(panel)
        check_icons(panel)
        assert panel.height() < 54
    press(window, "insertCurvePoint")
    assert find(window, "viewport").property("insertPointTool")
    QTest.keyClick(window, Qt.Key_Escape)
    press(window, "openFinalSkin")
    assert not panel.isVisible()
    press(window, "stageSCP")
    assert "Edit curve" in commands(panel)


def check_guide_regions(window):
    assert find(window, "drawingGuideLayer").isVisible()
    root = find(window, "guideLayer_root")
    assert root.isVisible()
    if not find(window, "guideModeSolver").isVisible():
        press(window, "Guide settingsToggle")
    press(window, "guideModeSolver")
    assert find(window, "guideBendingMultiplierValue").isVisible()
    assert not any(i.isVisible() and i.objectName() == "skinRootVerticesValue" for i in descendants(window.contentItem()))
    press(window, "Guide settingsToggle")
    assert root.isVisible() and not find(window, "guideBendingMultiplierValue").isVisible()


def check_surface_navigation(window):
    QTest.qWait(150)
    rail = find(window, "navigationPane")
    width = rail.width()
    press(window, "openModelControls")
    assert rail.width() == width
    press(window, "openGuideLayers")
    assert rail.width() == width and find(window, "hierarchy").isVisible()
    check_guide_regions(window)
    assert not find(window, "guidePaintAction").isVisible()
    check_stage_routes(window)


def check_stage_routes(window):
    press(window, "stageVCP")
    press(window, "openGuideLayers")
    assert find(window, "guidePaintAction").isVisible()
    press(window, "openFinalSkin")
    assert find(window, "skinPane").isVisible() and find(window, "hierarchy").isVisible()
    assert find(window, "skinConfigurationState").isVisible()
    press(window, "stageSCP")
    assert find(window, "guidingSurfacePane").isVisible()
    press(window, "openObjects")


def modifier_action(window, owner, action):
    press(window, owner)
    press(window, "menuItem" + action)


def check_surface_picker(window):
    window.resize(1050, 680)
    QTest.qWait(100)
    modifier_action(window, "addModifier", "Shrinkwrap…")
    choices = descendants(window.contentItem())
    picker = next(i for i in choices if i.isVisible() and i.objectName() == "surfaceRoleChoice")
    start = picker.mapToScene(QPointF(0, 0))
    end = picker.mapToScene(QPointF(picker.width(), picker.height()))
    assert start.x() >= 0 and start.y() >= 0
    assert end.x() <= window.width() and end.y() <= window.height()
    QTest.keyClick(window, Qt.Key_Escape)
    QTest.qWait(100)
    window.resize(1440, 900)


def check_modifiers(controller, window, bone):
    controller.selection_view.select(bone)
    QTest.qWait(140)
    modifier_action(window, "allProperties", "Deformers")
    check_surface_picker(window)
    modifier_action(window, "addModifier", "Subdivision")
    modifier_action(window, "addModifier", "Displacement")
    entries = controller.session.document.entity(bone).deformers
    first, second = (entry.id for entry in entries)
    press(window, "enableModifier_" + first)
    assert not controller.session.document.entity(bone).deformers[0].enabled
    press(window, "enableModifier_" + first)
    assert controller.session.document.entity(bone).deformers[0].enabled
    check_order_and_undo(controller, window, bone, first, second)


def check_order_and_undo(controller, window, bone, first, second):
    modifier_action(window, "modifierActions_" + second, "Move earlier")
    assert [b.id for b in controller.session.document.entity(bone).deformers] == [second, first]
    press(window, "expandModifier_" + second)
    card = next(i for i in descendants(window.contentItem()) if i.isVisible() and i.objectName() == "modifierCard_" + second)
    assert card.property("expanded")
    modifier_action(window, "modifierActions_" + second, "Remove binding")
    assert [b.id for b in controller.session.document.entity(bone).deformers] == [first]
    controller.run("undo", {})
    settle(controller)
    assert [b.id for b in controller.session.document.entity(bone).deformers] == [second, first]


def shell_pages(window):
    for page, field in (("Edges", "numericClamp"), ("Weights", "numericMinimum weight factor")):
        press(window, "shellMode" + page)
        assert find(window, field).isVisible()
        assert not find(window, "shellPresetCentered").isVisible()
    press(window, "shellModeNormals")
    assert not find(window, "numericClamp").isVisible()
    press(window, "shellModeShell")


def check_offset_undo(controller, bone):
    controller.run("undo", {})
    settle(controller)
    assert controller.session.document.entity(bone).thickness.offset == 0


def check_shell(controller, window, bone):
    window.resize(1050, 680)
    modifier_action(window, "allProperties", "Thickness")
    press(window, "toggleOverview")
    assert find(window, "pinnedOverview").isVisible()
    press(window, "toggleOverview")
    press(window, "shellAdd")
    press(window, "shellPresetCentered")
    assert controller.session.document.entity(bone).thickness.offset == 0
    press(window, "shellPresetOutward")
    assert controller.session.document.entity(bone).thickness.offset == 1
    check_offset_undo(controller, bone)
    shell_pages(window)
    press(window, "shellRemove")
    assert controller.session.document.entity(bone).thickness is None


def check_kind_search(controller, window, guide):
    controller.selection_view.rename(guide, "Reference path", "object")
    search = find(window, "outlinerSearch")
    search.setProperty("text", "CuRvE")
    QTest.qWait(90)
    rows = find(window, "hierarchy").property("model")
    if hasattr(rows, "toVariant"):
        rows = rows.toVariant()
    assert any(row["node"]["id"] == guide for row in rows)
    search.setProperty("text", "")


def check_body_editors(controller, window, bone, guide):
    check_kind_search(controller, window, guide)
    controller.selection_view.select(bone)
    QTest.qWait(90)
    assert find(window, "allProperties").property("text") == "Body fit"
    check_modifiers(controller, window, bone)
    check_shell(controller, window, bone)


def scenario(controller, window):
    check_surface_navigation(window)
    panel = find(window, "activeToolStrip")
    bone, guide = body_and_guide(controller)
    check_body_editors(controller, window, bone, guide)
    controller.run("workspace.update", {"hidden_categories": ["curves"]})
    controller.selection_view.select(guide)
    QTest.qWait(150)
    assert commands(panel) == {"Edit curve", "Split", "Branch", "Create body…", "Attach curve…"}
    assert controller.viewport_view.guideInk
    check_properties(window)
    check_point_row(window, panel)
    controller.selection_view.select("")
    QTest.qWait(100)
    assert not panel.isVisible() and not controller.viewport_view.guideInk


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
