"""Exercise the actual tissue inspection cutaway control on a guided muscle."""

from PySide6.QtCore import QMetaObject, QObject, Qt
from PySide6.QtGui import QFont, QFontDatabase
from tissue_editor_acceptance import (
    QQuickStyle,
    delete,
    native_runtime,
    profiler_application,
    run,
    settle,
)
from tissue_relaxation_acceptance import click
from ui_acceptance import find


def inspect(controller, window):
    from tests.test_tissue_workflow import assembly

    _, _, target = assembly(controller.session)
    controller.refresh()
    controller.selection_view.select(target)
    click(window, "inspectTab")
    panel = find(window, "tissueInspectionPanel")
    assert panel.property("visible")
    section = panel.findChild(QObject, "sectionEnabled")
    section.setProperty("checked", True)
    assert QMetaObject.invokeMethod(section, "toggled", Qt.DirectConnection)
    settle(controller)
    assert controller.section_tools.applies(target)


if __name__ == "__main__":
    QQuickStyle.setStyle("Basic")
    with native_runtime():
        app = profiler_application()
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/segoeui.ttf")
        app.setFont(QFont("Segoe UI"))
        try:
            run(inspect)
            print("Offscreen crop controls passed.")
        finally:
            delete(app)
