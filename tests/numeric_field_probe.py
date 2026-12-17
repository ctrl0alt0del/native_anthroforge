"""Exercise the production tissue inspector in a separate Qt GUI process."""

from PySide6.QtCore import QObject, QPointF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest

from anthroforge.desktop.app import create_engine, open_controller
from anthroforge.desktop.runtime import native_runtime
from tests.test_direct_membrane import draw


def open_field(controller, window):
    session = controller.session
    target = session.command("tissue.create", source=draw(session))
    session.command("tissue.inflation", target=target, changes=dict(minimum=0.0001256))
    session.wait()
    window.setProperty("stage", "VCP")
    controller.refresh()
    controller.selection_view.select(target)
    QTest.qWait(150)
    field = window.findChild(QObject, "numericMinimum thickness")
    assert field and field.isVisible()
    assert float(field.property("text")) == 0.0001256
    return field, target


def begin(window, field):
    centre = field.mapToScene(QPointF(field.width() / 2, field.height() / 2)).toPoint()
    QTest.mouseClick(window, Qt.LeftButton, pos=centre)
    assert field.hasActiveFocus() and field.property("textEditing")


def abandon(window, field, partial):
    original = field.property("text")
    begin(window, field)
    assert field.property("selectedText") == original != ""
    if partial:
        QTest.keyClick(window, partial)
    QTest.keyClick(window, Qt.Key_Tab)
    assert not field.property("textEditing")
    assert field.property("text") == original


def verify(controller, window):
    field, target = open_field(controller, window)
    session = controller.session
    cursor = session.history.cursor
    for partial in (None, Qt.Key_Backspace, Qt.Key_Minus, Qt.Key_Period):
        abandon(window, field, partial)
    assert session.history.cursor == cursor
    assert session.document.object(target).parts[0].a.inflation.minimum == 0.0001256
    begin(window, field)
    for char in "0.002":
        QTest.keyClick(window, Qt.Key(ord(char)))
    QTest.keyClick(window, Qt.Key_Return)
    session.wait()
    assert session.document.object(target).parts[0].a.inflation.minimum == 0.002
    assert session.history.cursor == cursor + 1


if __name__ == "__main__":
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication([])
    with native_runtime():
        controller, warnings = open_controller(None), []
        engine = create_engine(controller, warnings)
        try:
            verify(controller, engine.rootObjects()[0])
            assert not warnings, warnings
        finally:
            controller.close()
