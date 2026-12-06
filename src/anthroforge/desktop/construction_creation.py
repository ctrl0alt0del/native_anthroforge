"""Creation from ordered selected sources uses shared consumer operations."""

from anthroforge.core.construction import Curve
from anthroforge.core.curve_uses import CurveUse
from anthroforge.core.object_registry import validate_sources
from anthroforge.core.surfaces import Surface


def selected_curves(controller):
    records = controller.session.document.registry.construction
    return [
        key
        for key in controller.selection_view.selectedObjects
        if isinstance(records.get(key), Curve)
    ]


def surface(controller, kind):
    return controller.surface_creation.request(selected_curves(controller), kind)


def guided_surface(controller, interior):
    document = controller.session.document
    selected = [document.object(key) for key in selected_curves(controller)]
    if not selected or any(curve.engine != "GEODESIC" for curve in selected):
        raise ValueError("Select GEODESIC curves for the footprint and any material rows.")
    boundaries = [curve.id for curve in selected if curve.closed]
    rails = [curve.id for curve in selected if not curve.closed]
    if not boundaries or len(rails) == 1:
        raise ValueError("Select a closed outline and either zero or at least two open material rows.")
    args = dict(kind="AUTO" if rails else "PATCH", interior=interior, curves=rails or boundaries)
    if rails:
        args["boundaries"] = boundaries
    return controller.creation_selection.create("surface.create", args)


def surface_action(controller):
    curves = selected_curves(controller)
    if not curves:
        return dict(enabled=False, hint="Select one closed curve or two or more curves")
    kind = "PATCH" if len(curves) == 1 else "LOFT"
    hint = "Patch selected closed curve" if kind == "PATCH" else "Create Surface · Detect branches"
    try:
        item = Surface(kind=kind, curves=tuple(CurveUse(key) for key in curves))
        validate_sources(item, controller.session.document.registry.records)
        return dict(enabled=True, hint=hint)
    except ValueError as error:
        return dict(enabled=False, hint=str(error))


def create(editor, kind, shape, guide=None):
    controller, args = editor.controller, editor.create_arguments(kind, shape)
    curves = selected_curves(controller) if kind in ("BODY", "LOFT") else []
    if guide is not None:
        if guide != controller.selection or guide not in curves:
            return
        curves = [guide]
    operation = "primitive.from_curves" if curves else "primitive.create"
    if curves:
        args["curves"] = curves
    entity = controller.run(operation, args)
    if entity:
        controller.selection_view.select(entity)
        editor.setEditing(True)
