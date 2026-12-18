"""Tissue anatomy selection and shared command entry points, without a visible window."""

import pytest
from PySide6.QtCore import QCoreApplication

from anthroforge.desktop.controller import Controller
from tests.test_direct_membrane import draw
from tests.test_tissue_workflow import assembly


@pytest.fixture
def controller():
    app = QCoreApplication.instance() or QCoreApplication([])
    controller = Controller()
    controller.timer.stop()
    yield controller
    controller.close()
    assert app


def test_ready_inflation_preview_replaces_only_its_accepted_surface(controller):
    session = controller.session
    target = session.command("tissue.create", source=draw(session))
    session.wait(30)
    controller.refresh()
    before = {r["id"] for r in controller._render_rows}
    assert target in before
    session.command("tissue.preview", target=target, changes=dict(amount=.001))
    session.wait(20)
    controller.refresh()
    visible = {r["id"] for r in controller._render_rows}
    assert visible == (before - {target}) | {"preview:" + session.tissue_preview.token}
    session.command("tissue.preview.cancel")
    controller.refresh()
    assert {r["id"] for r in controller._render_rows} == before


def test_tissue_is_anatomy_with_mesh_and_no_transform(controller):
    _, source, target = assembly(controller.session)
    controller.refresh()
    controller.selection_view.select(target)
    row = controller.selection_view.selectedData
    assert row["is_tissue"] and not row["is_construction"]
    assert not row["transformable"]
    assert row["handle"] and row["source"] == source
    assert target in {r["id"] for r in controller.selection_view.treeRows}
    assert target not in controller.construction.records
    assert controller.viewport_view.selectionCenter()


def test_creation_selects_tissue_and_settings_preserve_source(controller):
    _, source, _ = assembly(controller.session)
    controller.refresh()
    controller.selection_view.select(source)
    key = controller.construction_view.createConstruction("tissue.create", dict(source=source))
    controller.session.wait()
    controller.refresh()
    assert controller.selection == key
    assert controller.selection_view.selectedData["is_tissue"]
    controller.session.wait()
    controller.refresh()
    assert controller.selection_view.selectedData["status"] == "ready"


def test_deleted_tissue_drops_scene_selection_and_undo_restores_record(controller):
    _, _, target = assembly(controller.session)
    controller.refresh()
    controller.selection_view.select(target)
    controller.run("object.delete", dict(target=target))
    controller.refresh()
    assert target not in controller.scene_projection.records
    assert not controller.selection
    controller.run("undo", {})
    controller.session.wait()
    controller.refresh()
    controller.selection_view.select(target)
    assert controller.selection_view.selectedData["is_tissue"]
