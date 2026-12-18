"""Interaction adapters invoke application commands; they do not edit document records."""

from PySide6.QtCore import QUrl

from anthroforge.application.membrane_geometry import BoundaryCrossing
from anthroforge.application.session import Session
from anthroforge.core.entities import descendants
from anthroforge.core.results import geometry_asset
from anthroforge.native import scene

from . import object_interaction
from .property_projection import PropertyProjection
from .quantity_values import INTEGER_FIELDS, decode
from .values import qml


def local_path(value):
    url = QUrl(value)
    return url.toLocalFile() if url.isLocalFile() else value


def refresh_after(controller, operation):
    from anthroforge.application.commands import resolve

    command = resolve(operation)
    numeric = getattr(controller, "numeric_edits", None)
    if command.kind == "query" or (numeric and numeric.active and command.kind == "edit"):
        return
    controller.refresh()


def run(controller, operation, arguments):
    try:
        result = invoke(controller, operation, arguments)
        refresh_after(controller, operation)
        return qml(result)
    except Exception as error:
        if operation == "membrane.boundary" and isinstance(error, BoundaryCrossing):
            controller.drawing_tools.membrane.conflict = error.segments
        numeric = getattr(controller, "numeric_edits", None)
        if numeric is not None:
            numeric.cancel()
        controller.message = str(error)
        controller.notify()
        return None


def invoke(controller, operation, arguments):
    before = controller.session.document
    result = controller.session.command(operation, **command_values(arguments))
    if operation == "scp.duplicate":
        copy_notice(controller, before, arguments["entity"])
    if operation in ("scp.empty", "scp.duplicate", "scp.wrap_root"):
        controller.selection = result
    return result


def copy_notice(controller, before, owner):
    from anthroforge.application import guide_batch_queries

    if notice := guide_batch_queries.copy_notice(before, owner):
        controller.message = notice


def command_values(value):
    """Snapshot projected records and restore exact integers at the Qt transport boundary."""
    if isinstance(value, PropertyProjection):
        return command_values(value.as_dict())
    if isinstance(value, dict):
        if value.keys() == INTEGER_FIELDS:
            return decode(value)
        return {key: command_values(item) for key, item in value.items()}
    if isinstance(value, list):
        return [command_values(item) for item in value]
    if type(value) is float and value.is_integer():
        return int(value)
    return value


def start_transform(controller, mode):
    controller.authoring.interaction.clearSnap()
    if controller.graph_display.active:
        return controller.graph_display.begin(mode)
    object_interaction.require_transform(controller)
    controller.viewport_view.drag_mode = mode
    if controller.authoring.active:
        from .authoring_actions import start_transform as start_components

        return start_components(controller.authoring, mode)
    if not controller.selection:
        return
    object_interaction.editable(controller)
    controller.session.begin()
    controller.viewport_view.drag_values = list(controller.selection_view.selectedData["trs"])
    controller.viewport_view.drag_mode = mode


def drag_transform(controller, axis, amount):
    from .transform_delta import axis_values

    transform_delta(controller, axis_values(controller.viewport_view.drag_mode, axis, amount))


def transform_delta(controller, values):
    from .transform_delta import object_values

    if controller.graph_display.gesture is not None:
        return controller.graph_display.delta(values)
    if controller.authoring.active:
        from .authoring_actions import transform_delta as component_delta

        return component_delta(controller.authoring, values)
    if not controller.viewport_view.drag_values or controller.session.history.before is None:
        return
    result = object_values(controller.session.engine, controller.viewport_view.drag_values, values)
    run(controller, *object_interaction.transform_command(controller, result))


def end_transform(controller, cancel=False):
    if controller.graph_display.gesture is not None:
        return controller.graph_display.end(cancel)
    if controller.session.history.before is not None:
        if not cancel:
            try:
                controller.authoring.interaction.confirm()
            except ValueError as error:
                controller.message = str(error)
        run(controller, "cancel" if cancel else "commit", {})
    controller.viewport_view.drag_values = []


def rebase_transform(controller, mode=""):
    if controller.session.history.before is None:
        return
    if mode:
        controller.authoring.interaction.clearSnap()
    if controller.graph_display.gesture is not None:
        controller.graph_display.rebase(mode)
    elif controller.authoring.active:
        from .authoring_actions import capture_transform

        controller.authoring.drag_mode = mode or controller.authoring.drag_mode
        capture_transform(controller.authoring)
    else:
        controller.viewport_view.drag_values = list(controller.selection_view.selectedData["trs"])


def selection_center(controller):
    selected = controller.authoring.transformData
    if not selected:
        selected = controller.selection_view.selectedData
    if not selected:
        return []
    if selected["id"] == "components" or selected.get("is_control"):
        return selected["trs"][:3]
    return selected_bounds(controller.session, selected)[0]


def new_document(controller):
    old = controller.session
    controller.session = Session(profiler=controller.profiler, preferences=old.preferences)
    scene.configure(controller.session.engine)
    old.close()
    controller.selection, controller.last_revision = "", -1
    controller.refresh()


def frame(controller):
    controller.frameRequested.emit(selection_frame(controller))


def selection_frame(controller):
    selected = controller.selection_view.selectedData
    if not selected:
        return [0.0, 0.0, 0.0, 4.0]
    if selected.get("is_control"):
        return [*selected["trs"][:3], 1.0]
    center, radius = selected_bounds(controller.session, selected)
    return [*center, max(0.02, radius * 2.5)]


def selected_bounds(session, selected):
    if selected.get("kind") == "IMPORTED_MESH":
        from .mesh_fit_scene import bounds

        return bounds(session.mesh_fit.get(selected["id"]))
    identity = selected.get("mirror_source", selected["id"])
    center, radius = frame_bounds(session, session.document.object(identity), selected["trs"][6:])
    if selected.get("mirror_source"):
        instance = session.document.mirrors.instances[selected["id"]]
        plane = session.document.mirrors.plane(instance).frame
        center = session.engine.world_point(plane, center)
    return center, radius


def frame_bounds(session, item, scales):
    if item.id in session.document.registry.authored:
        return object_interaction.bounds(session, item)
    key = geometry_asset(item)
    if not key:
        return group_bounds(session, item)
    bounds = session.assets[key].mesh.bounds
    local = [(bounds[i] + bounds[i + 3]) / 2 + item.geometry_offset[i] for i in range(3)]
    radius = max(bounds[i + 3] - bounds[i] for i in range(3)) * max(map(abs, scales))
    return session.engine.world_point(item.matrix, local), radius


def group_bounds(session, item):
    members = descendants(session.document.entities, item.id) - set(session.workspace.hidden)
    entities = [e for e in session.document.entities if e.id in members and geometry_asset(e)]
    if not entities:
        return session.engine.world_point(item.matrix, item.geometry_offset), 1.0
    handles = [session.assets[geometry_asset(e)].mesh.handle for e in entities]
    matrices = [scene.entity_frame(session.engine, e) for e in entities]
    bounds = scene.bounds(session.engine, handles, matrices)
    center = [(bounds[i] + bounds[i + 3]) * 0.5 for i in range(3)]
    return center, max(bounds[i + 3] - bounds[i] for i in range(3))
