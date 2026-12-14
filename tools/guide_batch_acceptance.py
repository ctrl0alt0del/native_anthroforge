"""Exercise guide selectors against the running desktop with a bounded numerical builder."""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from pytest import MonkeyPatch
from shiboken6 import delete
from ui_acceptance import click, find

from anthroforge.desktop.app import create_engine
from anthroforge.desktop.controller import Controller
from anthroforge.desktop.qt_profiler import profiler_application
from anthroforge.desktop.runtime import native_runtime
from anthroforge.desktop.style import configure
from tests.graph_fixtures import add_graph
from tests.test_skin_jobs import mock_builder


def prepare(controller):
    session = controller.session
    root = add_graph(session, "box", label="Spine")
    arm = add_graph(session, "capsule", root, "Humerus")
    ulna = add_graph(session, "small_box", arm, "Ulna")
    key = session.command("guide.batch.create", label="Arm", member=arm)
    session.command("guide.batch.assign", batch_id=key, member=ulna)
    for name, owner in (("Forearm", ulna), ("Shoulder", arm)):
        session.command("guide.batch.pass.create", batch_id=key, label=name, members=[owner])
    controller.refresh()
    controller.selection_view.select(arm)


def reveal(window, name):
    item = find(window, name)
    parent = item.parentItem()
    while parent and parent.property("contentY") is None:
        parent = parent.parentItem()
    offset = item.mapToItem(parent, QPointF()).y() - parent.height() / 2
    limit = parent.property("contentHeight") - parent.height()
    parent.setProperty("contentY", max(0, min(limit, parent.property("contentY") + offset)))
    QTest.qWait(80)


def choose(window, name, index):
    click(window, name)
    QTest.keyClick(window, Qt.Key_Home)
    for _ in range(index):
        QTest.keyClick(window, Qt.Key_Down)
    QTest.keyClick(window, Qt.Key_Return)
    QTest.qWait(100)


def enter(window, text):
    QTest.keyClick(window, Qt.Key_A, Qt.ControlModifier)
    for char in text:
        QTest.keyClick(window, char)
    QTest.keyClick(window, Qt.Key_Return)
    QTest.qWait(100)


def action(window, menu, command):
    click(window, menu)
    click(window, command)


def check_creation(window, session):
    action(window, "guideBatchActions", "newGuideBatch")
    assert window.activeFocusItem().objectName() == "newBatchName"
    enter(window, "Arm")
    assert len(session.command("guide.batch.list")) == 1
    assert window.activeFocusItem().property("text") == "Arm"
    enter(window, "Feet")
    assert find(window, "guideBatchSelector").property("currentText") == "Feet"
    choose(window, "batchPreset", 2)
    assert find(window, "guideBatchSelector").property("currentText") == "Feet"
    assert [b["preset"] for b in session.command("guide.batch.list")] == ["General", "Feet"]
    action(window, "guideBatchActions", "renameGuideBatch")
    enter(window, "Toes")
    assert find(window, "guideBatchSelector").property("currentText") == "Toes"
    choose(window, "guideBatchSelector", 0)


def check_pass_name(window):
    choose(window, "batchPassSelector", 1)
    action(window, "batchPassActions", "newBatchPass")
    enter(window, "Forearm")
    assert window.activeFocusItem().property("text") == "Forearm"
    QTest.keyClick(window, Qt.Key_Escape)
    QTest.qWait(100)
    assert find(window, "batchPassSelector").property("currentText") == "Shoulder"


def check_pass(window, session):
    choose(window, "batchPassSelector", 0)
    click(window, "separateMirrors")
    assert find(window, "batchPassSelector").property("currentText") == "Forearm"
    action(window, "batchPassActions", "deleteBatchPass")
    rows = session.command("guide.batch.list")[0]["passes"]
    assert [p["label"] for p in rows] == ["Shoulder"]
    QTest.keyClick(window, Qt.Key_Z, Qt.ControlModifier)
    QTest.qWait(100)
    assert find(window, "batchPassSelector").property("currentText") == "Forearm"


def check_targets(window):
    reveal(window, "batchMember")
    choose(window, "batchMember", 1)
    reveal(window, "changePassMember")
    click(window, "changePassMember")
    assert find(window, "batchMember").property("currentText") == "Ulna"
    click(window, "changePassMember")
    reveal(window, "batchTopicRemesh")
    click(window, "batchTopicRemesh")
    reveal(window, "batchHull")
    choose(window, "batchHull", 1)
    choose(window, "batchHullGroup", 1)
    enter(window, "Palm")
    assert find(window, "batchHull").property("currentText") == "Shoulder"
    assert find(window, "batchHullGroup").property("currentText") == "Palm"


def check_contributor(window):
    reveal(window, "guideModeContributor")
    click(window, "guideModeContributor")
    reveal(window, "editContributorBatch")
    assert not find(window, "scpPatchRemeshDensity").isVisible()
    click(window, "scpOverridePatchDensity")
    assert find(window, "scpPatchRemeshDensity").isVisible()
    click(window, "scpOverridePatchDensity")
    click(window, "editContributorBatch")
    assert find(window, "guideBatchSelector").property("currentText") == "Arm"
    assert find(window, "batchHull").isVisible()
    assert not find(window, "batchPreset").isVisible()
    assert not find(window, "batchPassSelector").isVisible()


def inspect(window, session):
    window.resize(1380, 980)
    QTest.qWait(300)
    click(window, "openGuideLayers")
    if not find(window, "guideModeBatches").isVisible():
        click(window, "Guide settingsToggle")
    click(window, "guideModeBatches")
    reveal(window, "guideBatchSelector")
    check_creation(window, session)
    click(window, "batchTopicPasses")
    check_pass_name(window)
    check_pass(window, session)
    check_targets(window)
    check_contributor(window)


def run():
    configure()
    app = profiler_application()
    with native_runtime(), MonkeyPatch.context() as patch:
        mock_builder(patch)
        controller, warnings = Controller(), []
        prepare(controller)
        engine = create_engine(controller, warnings)
        try:
            inspect(engine.rootObjects()[0], controller.session)
            assert not warnings, warnings
        finally:
            controller.close()
            delete(engine)
    assert app


if __name__ == "__main__":
    run()
    print("Guide batch actions, pass edits, remeshing and contributor navigation passed.")
