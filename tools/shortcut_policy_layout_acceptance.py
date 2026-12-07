"""Exercise shortcut policy editing and the resizable evidence drawer in the native workbench."""

import os
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from shiboken6 import delete
from shortcuts_migration_ui import activate, driver
from ui_acceptance import find
from workbench_layout_acceptance import press, settle

from anthroforge.desktop.app import create_engine
from anthroforge.desktop.controller import Controller
from anthroforge.desktop.qt_profiler import profiler_application
from anthroforge.desktop.runtime import native_runtime
from anthroforge.desktop.style import configure


def fixture(controller):
    session = controller.session
    parent = session.command("primitive.create", kind="BODY", name="Humerus")
    child = session.command("primitive.create", kind="BODY", parent=parent, name="Forearm attachment along the elbow")
    reference = dict(target=parent, path=["transform", "scale"], component=2)
    shortcut = session.command("shortcut.expose", reference=reference, label="Humerus Length")
    shared = driver(session, parent, child)
    settle(controller)
    controller.selection_view.select(parent)
    return parent, child, shortcut, shared


def choose(window, group, name):
    pages = find(window, group)
    index = pages.property("topics").toVariant().index(name)
    if find(window, group + "Menu").isVisible():
        activate(find(window, group + "Menu"), index)
    else:
        press(window, group + name)
    QTest.qWait(100)
    assert pages.property("current") == name


def capture(window, name):
    folder = os.environ.get("AF_SHORTCUT_CAPTURES")
    if folder:
        assert window.grabWindow().save(str(Path(folder) / (name + ".png")))


def verify_property(window, controller, child, key):
    press(window, "editShortcut_" + key)
    choose(window, "shortcutTopics", "Attachment policy")
    assert find(window, "policyDescendant").property("currentValue") == child
    choose(window, "policyFields", "Rotation")
    activate(find(window, "policy_follow_rotation"), 2)
    settle(controller)
    policy = controller.session.command("shortcut.attachment_policy", shortcut=key)["policy"]
    assert [(row["target"], row["follow_rotation"]) for row in policy["descendants"]] == [(child, "DISABLED")]
    assert not find(window, "policyFieldsAnchors").property("checked")
    capture(window, "property-policy")


def verify_resize(window):
    drawer = find(window, "evidenceDrawer")
    before = drawer.height()
    center = drawer.mapToScene(QPointF(drawer.width() / 2, -5)).toPoint()
    target = center - QPoint(0, 95)
    QTest.mousePress(window, Qt.LeftButton, pos=center)
    QTest.mouseMove(window, target, 80)
    QTest.mouseRelease(window, Qt.LeftButton, pos=target)
    QTest.qWait(100)
    assert drawer.height() > before + 65, (before, drawer.height())
    return drawer.height()


def verify_comparison(window):
    choose(window, "evidenceTopics", "Compare")
    assert not find(window, "shortcutChangeCount").isVisible()
    press(window, "captureShortcutBaseline")
    assert find(window, "clearShortcutBaseline").isVisible()
    press(window, "clearShortcutBaseline")
    assert not find(window, "shortcutChangeCount").isVisible()


def verify_report(window, controller, key):
    controller.shortcut_panel.editor.select("")
    QTest.qWait(100)
    press(window, "shortcutStatus_" + key)
    assert find(window, "evidenceTopics").property("current") == "Anatomy"
    height = verify_resize(window)
    verify_comparison(window)
    for name in ("Attachments", "Formulas", "Updates", "Anatomy"):
        choose(window, "evidenceTopics", name)
    capture(window, "shortcut-report")
    press(window, "closeEvidence")
    controller.shortcut_panel.editor.select("")
    QTest.qWait(100)
    press(window, "shortcutStatus_" + key)
    assert abs(height - find(window, "evidenceDrawer").height()) <= 1


def verify_driver(window, controller, parent, driver_id):
    press(window, "closeEvidence")
    controller.shortcut_panel.editor.select(driver_id)
    QTest.qWait(100)
    choose(window, "shortcutTopics", "Attachment policy")
    options = controller.shortcut_panel.editor.policies.scopeOptions
    activate(find(window, "shortcutAttachmentScope"), next(i for i, option in enumerate(options) if option["id"] == parent))
    assert controller.session.command("driver.inspect", driver=driver_id)["policy"]["scope"] == parent
    choose(window, "shortcutTopics", "Formulas")
    assert find(window, "drivingFormulaList").isVisible()
    capture(window, "driver-formulas")


def exercise(window, controller):
    window.resize(1440, 900)
    parent, child, key, shared = fixture(controller)
    press(window, "openModelControls")
    capture(window, "model-controls")
    verify_property(window, controller, child, key)
    verify_report(window, controller, key)
    window.resize(1050, 680)
    QTest.qWait(120)
    verify_driver(window, controller, parent, shared)


def main():
    configure()
    with native_runtime():
        application = profiler_application()
        controller, warnings = Controller(), []
        engine = create_engine(controller, warnings)
        try:
            assert engine.rootObjects(), warnings
            exercise(engine.rootObjects()[0], controller)
            assert not warnings, warnings
        finally:
            controller.close()
            delete(engine)
            application.processEvents()


if __name__ == "__main__":
    main()
