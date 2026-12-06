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
    return controller.session.document.entity(bone).primitive.curves[0].curve


def check_properties(window):
    press(window, "allProperties")
    press(window, "menuItemTransform")
    assert find(window, "allProperties").property("text") == "Transform"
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
    press(window, "finishComponentEdit")


def check_surface_navigation(window):
    press(window, "openGuideLayers")
    assert find(window, "guidingSurfacePane").isVisible()
    assert find(window, "drawingGuideLayer").isVisible()
    press(window, "openFinalSkin")
    assert find(window, "skinPane").isVisible()
    assert find(window, "skinConfigurationState").isVisible()
    press(window, "openObjects")
    assert not find(window, "skinPane").isVisible()


def scenario(controller, window):
    check_surface_navigation(window)
    panel = find(window, "activeToolStrip")
    guide = body_and_guide(controller)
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
