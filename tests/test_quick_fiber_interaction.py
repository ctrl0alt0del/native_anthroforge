"""Desktop authoring adopts the selected geodesic and preserves rejected selections."""

import pytest
from PySide6.QtCore import QCoreApplication

from anthroforge.core.fibers import Fiber
from anthroforge.desktop.controller import Controller
from tests.test_guide_fiber_workflow import guide_curve


@pytest.fixture
def controller():
    app = QCoreApplication.instance() or QCoreApplication([])
    value = Controller()
    value.timer.stop()
    yield value
    value.close()
    assert app


def test_desktop_creates_and_selects_a_guide_fiber(controller, monkeypatch):
    key = guide_curve(controller.session, monkeypatch)
    controller.refresh()
    controller.selection_view.select(key)
    result = controller.construction_view.createConstruction("fiber.create", dict(curve=key))
    assert controller.selection == result
    assert isinstance(controller.session.document.object(result), Fiber)
    assert controller.session.document.object(key).id == key


def test_desktop_rejects_an_ordinary_curve_and_keeps_the_selection(controller):
    source = controller.run("curve.create", dict(engine="POLYLINE"))
    controller.session.wait()
    controller.refresh()
    controller.selection_view.select(source)
    result = controller.construction_view.createConstruction("fiber.create", dict(curve=source))
    assert result is None and controller.selection == source
    assert not any(isinstance(item, Fiber) for item in controller.session.document.objects)
