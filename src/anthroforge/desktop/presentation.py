"""Desktop projections of shared presentation policy; no geometry evaluation."""

from anthroforge.core import presentation
from anthroforge.core.construction import Curve
from anthroforge.core.units import factor

PARTS = {
    "position": "points",
    "left": "handles",
    "right": "handles",
    "lattice": "cages",
    "control": "hooks",
    "vertex": "points",
    "base": "points",
    "tissue_control": "points",
    "field": "points",
}


def state(controller):
    view = controller.session.workspace
    return dict(
        members=view.members,
        focused=view.focused,
        mirror_display=view.mirror_display,
        display_units=view.display_units,
        unit_factor=factor(view.display_units),
        hidden_categories=view.hidden_categories,
        unpickable_categories=view.unpickable_categories,
        editing=controller.session.history.before is not None,
        object_count=len(controller.session.document.registry.records),
        cursor=view.cursor,
    )


def curve_editing(editor):
    if not editor.editing or editor.category != "CURVE":
        return False
    controller = editor.controller
    key = controller.selection
    if controller.neighborhood.members and key not in controller.neighborhood.members:
        return False
    item = controller.session.document.registry.records.get(key)
    if isinstance(item, Curve):
        return True
    primitive = getattr(item, "primitive", None)
    return bool(primitive and primitive.curves and key not in controller.session.workspace.hidden)


def owner_pickable(editor):
    controller = editor.controller
    row = controller.selection_view.selectedData
    if row.get("pickable"):
        return True
    workspace = controller.session.workspace
    unlocked = controller.selection not in workspace.unpickable
    return (curve_editing(editor) and not row.get("readonly") and unlocked
            and "curves" not in workspace.unpickable_categories)


def allows(editor, category, picking=False):
    if category == "curves" and curve_editing(editor):
        workspace = editor.controller.session.workspace
        return not picking or category not in workspace.unpickable_categories
    policy = presentation.pickable if picking else presentation.visible
    return policy(editor.controller.session.workspace, category)


def component(editor, reference, picking=False):
    return allows(editor, PARTS[reference["part"]], picking)


def geometry_flags(workspace, flags):
    return dict(
        surface_visible=flags["visible"] and presentation.visible(workspace, "geometry"),
        surface_pickable=flags["pickable"] and presentation.pickable(workspace, "geometry"),
    )
