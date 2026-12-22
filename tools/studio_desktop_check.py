"""Inspect a fresh local six-checkpoint project in the actual desktop engine."""
import argparse
from pathlib import Path

from PySide6.QtCore import QObject, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from qualify_studio import PROJECT, adopt, options, prepare
from shiboken6 import delete, getCppPointer

from anthroforge.desktop import app, style
from anthroforge.native.mesh import NativeCancellation


def window(name, owner):
    QTest.qWait(450)
    value = next(w for w in QGuiApplication.allWindows() if w.objectName() == name)
    assert getCppPointer(value.transientParent()) == owner
    assert value.modality() == Qt.WindowModality.WindowModal
    value.resize(1050,680)
    QTest.qWait(420)
    assert value.transientParent().property("modalOpen")
    return value


def inspect_graph(controller, owner):
    controller.graph_editor.setOpen(True)
    graph = window("scpEditorWindow", owner)
    assert graph.grabWindow().save("build/graph-window.png")
    graph.showMaximized()
    QTest.qWait(200)
    graph.showNormal()
    QTest.qWait(200)
    graph.close()
    QTest.qWait(150)


def load(controller, root, case):
    session = controller.session
    controller.timer.stop()
    adopt(session, root/"skeleton-v3"/PROJECT)
    draft, _ = prepare(session, root, case, NativeCancellation(session.engine))
    session.begin()
    session.mesh_fit.replace(None, draft)
    session.commit()
    controller.selection = draft.id
    controller.mesh_fit.sync()
    controller.notify()
    return draft


def study(controller, owner, draft):
    panel = controller.mesh_fit.studio
    panel.show(True)
    modal = window("vcpStudioWindow", owner)
    assert modal.grabWindow().save("build/studio-mesh.png")
    render(controller, panel, draft, modal)
    capture(modal)
    create(controller, modal, draft)
    QTest.qWait(200)


def advance(modal):
    button = modal.findChild(QObject, "studioNext")
    assert button.isEnabled() and button.isVisible(), button.property("text")
    print("click", ascii(button.property("text")))
    center = button.mapToScene(button.boundingRect().center()).toPoint()
    QTest.mouseClick(modal, Qt.LeftButton, Qt.NoModifier, center)
    QTest.qWait(450)


def create(controller, modal, draft):
    advance(modal)
    session = controller.session
    assert not session.mesh_fit.drafts, controller.message
    assert session.document.object(controller.selection).name == draft.name
    session.command("undo")
    assert session.mesh_fit.get(draft.id) is draft
    session.command("redo")
    assert not session.mesh_fit.drafts


def render(controller, panel, draft, modal):
    advance(modal)
    assert modal.property("page") == 1
    modal.field("morphology","gain",.85)
    assert panel.state["options"]["morphology"]["gain"] == .85
    panel.move(-1)
    assert "morphology" not in panel.state["options"]
    for key, value in options(draft.name).items():
        panel.change(key, value)
    steps(controller,panel,modal)
    print("review", panel.state.get("valid"), panel.state.get("error"))
    assert panel.state["valid"], panel.state["message"]


def steps(controller,panel,modal):
    for index in range(2,8):
        advance(modal)
        controller.session.wait()
        panel.refresh()
        QTest.qWait(240)
        assert modal.property("page") == index
        assert not panel.state['error'], panel.state['error']
        assert modal.grabWindow().save(f"build/{panel.state['mesh']}-page{index}.png")


def capture(modal):
    for page in [5,6,7]:
        modal.setProperty("page",page)
        QTest.qWait(600)
        assert modal.grabWindow().save(f"build/studio-page{page}.png")
    modal.showMaximized()
    QTest.qWait(250)
    modal.showNormal()
    QTest.qWait(250)
    print("restored", modal.width(), modal.height())


def exercise(args):
    gui = QGuiApplication([])
    controller, warnings = app.open_controller(None), []
    engine = app.create_engine(controller, warnings)
    try:
        check_windows(controller, engine, args)
    finally:
        print("warnings", warnings[:15])
        delete(engine)
        controller.close()
        delete(gui)


def check_windows(controller, engine, args):
    root, = engine.rootObjects()
    root.setPosition(-6000,-4000)
    owner = getCppPointer(root)
    inspect_graph(controller, owner)
    assert not engine.rootObjects()[0].property("modalOpen")
    study(controller, owner, load(controller, args.root, args.case))
    assert not engine.rootObjects()[0].property("modalOpen")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", default="serratus", nargs="?")
    style.configure()
    with app.native_runtime():
        exercise(parser.parse_args())
