"""Gesture-level point placement preserves provisional data and coherent undo."""

import pytest
from PySide6.QtCore import QCoreApplication

from anthroforge.desktop.controller import Controller
from tests.test_strokes import pointer


@pytest.fixture
def controller():
    app = QCoreApplication.instance() or QCoreApplication([])
    value = Controller()
    value.timer.stop()
    yield value
    value.close()
    assert app


def click(tool, x, y=0):
    tool.pointer(pointer(x, y), [0, 0, -1], True)
    tool.release()


def test_two_clicks_then_finish_creates_one_curve_and_undo_restores_empty_document(controller):
    tool, session = controller.drawing_tools, controller.session
    tool.begin("POINTS")
    before = session.history.cursor
    click(tool, 0)
    assert tool.mode == "POINTS" and tool.state["count"] == 1 and not session.document.objects
    click(tool, 1)
    assert tool.can_finish_curve and not session.document.objects
    tool.finish()
    session.wait(5)
    assert not tool.mode and len(session.document.objects[0].points) == 2
    assert session.history.cursor == before + 1
    check_undo_redo(session)


def check_undo_redo(session):
    session.command("undo")
    assert not session.document.objects
    session.command("redo")
    session.wait(5)
    assert len(session.document.objects[0].points) == 2


def test_continuation_and_backspace_do_not_commit_provisional_points(controller):
    tool = controller.drawing_tools
    tool.begin("POINTS")
    for i in range(4):
        click(tool, i)
    assert tool.mode == "POINTS" and not controller.session.document.objects
    tool.removeLast()
    assert tool.state["count"] == 3
    click(tool, 4)
    tool.finish()
    controller.session.wait(5)
    assert not tool.mode and len(controller.session.document.objects[0].points) == 4


def test_closed_early_finish_retains_draft(controller):
    tool = controller.drawing_tools
    tool.setting("closed", True)
    tool.begin("POINTS")
    click(tool, 0)
    click(tool, 1)
    tool.finish()
    assert tool.mode == "POINTS" and tool.state["count"] == 2
    assert "three" in controller.message and not controller.session.document.objects
    click(tool, 1, 1)
    tool.finish()
    controller.session.wait(5)
    assert controller.session.document.objects[0].closed and not tool.mode


def test_cancel_creates_nothing(controller):
    tool = controller.drawing_tools
    tool.begin("POINTS")
    click(tool, 5)
    tool.cancel()
    assert not controller.session.document.objects
