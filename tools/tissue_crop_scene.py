"""Hidden GPU qualification of inspection cropping without replacing anatomy."""

from pathlib import Path

from PySide6.QtGui import QGuiApplication
from PySide6.QtQuickControls2 import QQuickStyle
from tissue_scene_acceptance import frames, settle

from anthroforge.desktop.controller import Controller
from anthroforge.desktop.offscreen import Offscreen
from anthroforge.desktop.runtime import native_runtime
from tests.test_tissue_workflow import assembly


def scene(controller):
    _, _, target = assembly(controller.session)
    controller.refresh()
    controller.selection_view.select(target)
    controller.run("view.isolate", dict(targets=[target]))
    hidden = dict(skin_display="NONE", show_scp_guide=False, show_vcp_guide=False)
    controller.run("workspace.update", hidden)
    controller.authoring.setEditing(False)
    controller.tissue_inspection.set_view("final", "", "Overlay")
    controller.cameraRequested.emit([0, 0, 0.51, -85, 0, 0, 1.6], True)
    return target


def render(controller, renderer, app):
    target = scene(controller)
    before = controller.session.document.object(target)
    output = Path("build/022-tissue")
    output.mkdir(parents=True, exist_ok=True)
    for name, settings in crop_views():
        controller.run("tissue.crop", dict(target=target, changes=settings))
        settle(controller)
        image = frames(controller, renderer, app)
        assert image.save(str(output / (name + "-gpu.png")))
        assert controller.section_tools.applies(target) == settings["enabled"]
        assert controller.session.document.object(target) == before


def crop_views():
    return (("partial", dict(enabled=True, origin=[0.0317, 0, 0])),
            ("fully-hidden", dict(enabled=True, origin=[100, 0, 0])),
            ("restored", dict(enabled=False)))


def gpu(app):
    controller, warnings = Controller(), []
    renderer = Offscreen(controller, warnings)
    try:
        render(controller, renderer, app)
        assert not warnings, warnings
    finally:
        renderer.close()
        controller.close()


if __name__ == "__main__":
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication([])
    with native_runtime():
        gpu(app)
        print("Hidden GPU inspection cutaway and restoration passed.")
