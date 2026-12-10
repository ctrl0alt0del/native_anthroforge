"""The graph SCP editor window's panel, headless (specification §3, §9): slow steps run on the
worker, a change that would reset later work waits for confirmation and names what it discards,
undo brings the discarded work back, and the window state reports each stage."""

import time

import numpy as np
import pytest
from PySide6.QtCore import QCoreApplication, QUrl

from anthroforge.desktop.controller import Controller
from anthroforge.native.mesh import GeometryEngine
from tests.test_graph_mirroring import PLANE, SOURCE, _bone
from tests.test_graph_preparation import _stl


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    app = QCoreApplication.instance() or QCoreApplication([])
    controller = Controller()
    controller.timer.stop()
    path = tmp_path_factory.mktemp("source") / "bone.stl"
    vertices, triangles = _bone(GeometryEngine())
    _stl(path, vertices[triangles])
    editor = controller.graph_editor
    editor.newFromMesh(QUrl.fromLocalFile(str(path)).toString(), 1.0, False)
    _wait(editor)
    yield editor
    controller.close()
    assert app


def _wait(editor, seconds=60.0):
    deadline = time.monotonic() + seconds
    while editor.jobs.busy and time.monotonic() < deadline:
        QCoreApplication.processEvents()
        time.sleep(0.01)
    assert not editor.jobs.busy and not editor.state["error"], editor.state["error"]


def _place_and_extract(editor):
    plane = dict(point=list(PLANE.point), normal=list(PLANE.normal), side=SOURCE)
    editor.request("placeMirror", plane)
    editor.request("extract", {})
    _wait(editor)


def test_the_workflow_runs_through_the_panel(panel):
    state = panel.state
    assert state["stage"] == "Preparation" and state["preparation"]["closed"]
    _place_and_extract(panel)
    state = panel.state
    assert state["stage"] == "Graph" and state["graph"]["available"]
    assert state["stages"] == dict(Preparation=True, Graph=True, Shape=True)
    assert panel.sceneData["meshes"] and panel.sceneData["points"]


def test_a_reset_waits_for_confirmation_and_undo_restores(panel):
    controls = np.array(panel.current.document.shape.controls)
    controls[1, :3] = (0.0, 0.0, 0.05)
    panel.request("controls", dict(values=controls.tolist()))
    edited = panel.current.document
    panel.request("threshold", dict(value=0.0))
    removed = ["edits of the controls it removes"]
    assert panel.state["pending"] == dict(action="threshold", resets=removed)
    panel.cancelPending()
    assert panel.current.document is edited and panel.state["pending"] is None
    panel.request("threshold", dict(value=0.0))
    panel.confirm()
    assert panel.current.document.graph.threshold == 0.0
    panel.undo()
    assert panel.current.document is edited


def test_save_marks_the_file_clean(panel, tmp_path):
    assert panel.state["dirty"]
    path = tmp_path / "bone.afgraph"
    assert panel.saveAs(QUrl.fromLocalFile(str(path)).toString())
    assert path.exists() and not panel.state["dirty"] and panel.state["fileName"] == path.name


def test_add_to_document_brings_the_bone_into_the_main_document(panel):
    if panel.current.document.graph is None:
        _place_and_extract(panel)
    session = panel.controller.session
    assert panel.state["canAdd"] and panel.addToDocument()
    session.wait()
    graphs = [e for e in session.document.entities if e.primitive and e.primitive.kind == "GRAPH"]
    assert len(graphs) == 1 and graphs[0].result.status == "ready", graphs
    assert panel.state["notice"].startswith("Added ") and not panel.state["error"]
