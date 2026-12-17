"""Initial camera/selection restoration after asynchronous project adoption."""

from .controller_actions import selection_frame


def prepare(controller, project):
    controller.viewport_view.camera_workspace = None
    controller.viewport_view.restore_camera()
    if project and controller.session.document.entities:
        controller.selection_view.select(controller.session.document.entities[0].id)
        workspace = controller.session.workspace
        if workspace.camera == (0.0, 0.0, 0.0, -20.0, 25.0, 0.0, 4.0):
            x, y, z, distance = selection_frame(controller)
            camera = [x, y, z, *workspace.camera[3:6], distance]
            controller.cameraRequested.emit(camera, workspace.orthographic)


def adopted(controller):
    if getattr(controller, "initial_project", False):
        controller.initial_project = False
        prepare(controller, True)
