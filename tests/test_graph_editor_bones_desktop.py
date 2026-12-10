"""The graph editor window and document bones, headless (specification_052 §3, §4): New SCP from
mesh asks the editor for the mesh, Edit in graph editor holds the bone until the editor lets it
go, and Apply writes it back."""

from dataclasses import replace

import pytest
from PySide6.QtCore import QCoreApplication

from anthroforge.application import graph_editor_shape as shape
from anthroforge.desktop.controller import Controller
from tests.conftest import wait_for_geometry
from tests.graph_fixtures import graph_path


@pytest.fixture
def controller():
    app = QCoreApplication.instance() or QCoreApplication([])
    controller = Controller()
    controller.timer.stop()
    yield controller
    controller.close()
    assert app


def _bone(controller):
    session = controller.session
    entity = session.command("import", path=str(graph_path("branched")))["entity_id"]
    wait_for_geometry(session, entity)
    session.wait()
    return entity


def test_new_scp_from_mesh_opens_the_editor_and_asks_for_the_mesh(controller):
    panel, asked = controller.graph_editor, []
    panel.newRequested.connect(lambda: asked.append(True))
    panel.startNewFromMesh()
    assert panel.opened and asked == [True]


def test_edit_in_graph_editor_holds_the_bone_and_apply_writes_it_back(controller):
    panel, session = controller.graph_editor, controller.session
    entity = _bone(controller)
    assert panel.editEntity(entity)
    state = panel.state
    assert state["editing"] == session.document.entity(entity).name
    assert state["canApply"] and not state["dirty"] and panel.opened
    assert controller.run("graph.update", dict(entity=entity, faces=600)) is None
    _scale_first_control(panel)
    assert panel.state["dirty"] and panel.applyToDocument()
    assert len(session.document.entity(entity).construction.controls) == 1
    assert not panel.state["dirty"] and panel.state["notice"].startswith("Applied to")
    panel.closeFile()
    assert entity not in session.graph_holds
    assert controller.run("graph.update", dict(entity=entity, faces=600)) is not None


def _scale_first_control(panel):
    current = panel.current
    panel._push(shape.set_controls(current, shape.scaled(current, 0, (1.3, 1.0, 1.0))))


def test_closing_the_window_releases_the_bone(controller):
    panel, session = controller.graph_editor, controller.session
    entity = _bone(controller)
    assert panel.editEntity(entity) and entity in session.graph_holds
    panel.setOpen(False)
    assert entity not in session.graph_holds and not panel.state["editing"]


def test_an_apply_that_breaks_a_surface_binding_is_reviewed_before_it_applies(controller):
    panel, review = controller.graph_editor, controller.graph_replacement
    entity, child = _bone_with_marker(controller)
    assert panel.editEntity(entity)
    _new_face_target(panel)
    assert not panel.applyToDocument() and review.active and panel.state["dirty"]
    assert _reviewed(controller) == [child]
    review.apply([row["key"] for row in review.state["changes"]])
    assert not panel.state["dirty"] and panel.state["notice"] == "Applied to branched."
    assert controller.session.document.entity(entity).construction.faces == _faces(panel)


def _bone_with_marker(controller):
    """The branched bone with a catalogue region on its surface."""
    entity = _bone(controller)
    session = controller.session
    region = session.command("catalogue.region.set", target=entity, name="Patch", triangles=[0])
    session.wait()
    return entity, region


def _reviewed(controller):
    """The review's targets, once the assessment finished and asked the dialog to open."""
    shown = []
    controller.graph_replacement.reviewRequested.connect(lambda: shown.append(True))
    controller.session.wait(10)
    controller.notify()
    assert shown
    return [row["target"] for row in controller.graph_replacement.state["changes"]]


def _new_face_target(panel):
    current = panel.current
    surface = current.document.shape.surface
    settings = replace(surface, faces=surface.faces + 200)
    panel._push(shape.set_surface(panel.session, current, settings))


def _faces(panel):
    return panel.current.document.shape.surface.faces
