"""Small construction interaction workflows built from application commands."""

from anthroforge.application import control_frames
from anthroforge.core.entities import IDENTITY
from anthroforge.native import components, construction
from anthroforge.native.scene import entity_frame

from . import authoring_state


def selected_rows(editor):
    return [row for row in editor.rows if authoring_state.component_key(row[0]) in editor.selection]


def report_error(controller, error):
    controller.message = str(error)
    controller.notify()


def start_transform(editor, mode):
    editor.drag_mode = mode
    capture_transform(editor)
    editor.controller.session.begin()


def capture_transform(editor):
    editor.drag_rows = transform_rows(editor)
    if any(ref["part"] in authoring_state.READ_ONLY_PARTS for ref, _, _ in editor.drag_rows):
        raise ValueError("These vertices support membership or weights, not coordinate editing.")
    editor.drag_center = editor.transformData.get("trs", [0, 0, 0])[:3]
    editor.drag_control = selected_control_frame(editor)


def transform_rows(editor):
    selected = selected_rows(editor)
    if editor.drag_mode == "Move":
        return selected
    points = {
        (r["owner"], r.get("curve"), r.get("point"))
        for r, _, _ in selected
        if r["part"] == "position"
    }
    return [
        row
        for row in editor.rows
        if authoring_state.component_key(row[0]) in editor.selection
        or (row[0]["owner"], row[0].get("curve"), row[0].get("point")) in points
    ]


def selected_control_frame(editor):
    session = editor.controller.session
    if editor.state.get("is_control"):
        return control_frames.stable_frame(
            session, session.document.control(editor.controller.selection)
        )
    return None


def drag_transform(editor, axis, amount):
    from .transform_delta import axis_values

    transform_delta(editor, axis_values(editor.drag_mode, axis, amount))


def transform_delta(editor, values):
    session = editor.controller.session
    if session.history.before is None:
        return
    try:
        apply_delta(editor, values)
        editor.controller.refresh()
    except ValueError as error:
        report_error(editor.controller, error)


def apply_delta(editor, values):
    from .transform_delta import matrix

    if editor.drag_control and (
        not editor.drag_rows or editor.drag_rows[0][0]["part"] == "control"
    ):
        return drag_control(editor, values)
    engine = editor.controller.session.engine
    delta = matrix(engine, editor.drag_center, values)
    points = components.transformed(engine, [r[1] for r in editor.drag_rows], delta)
    apply_points(editor, points)


def drag_control(editor, delta):
    from .transform_delta import object_values

    session = editor.controller.session
    initial = session.engine.decompose(editor.drag_control)
    world = session.engine.transform(object_values(session.engine, initial, delta))
    control = session.document.control(editor.controller.selection)
    local = control_frames.authored_frame(session, control, world)
    values = session.engine.decompose(local)
    editor.controller.run("control.transform", dict(control=control.id, values=values))


def point_target(reference):
    """The object whose frame a dragged point's local position is expressed in."""
    return reference["owner"]


def local_positions(editor, points):
    session, groups = editor.controller.session, {}
    if len(points) != len(editor.drag_rows):
        raise ValueError("Transform points must match the selected components.")
    for index, (reference, _, _) in enumerate(editor.drag_rows):
        groups.setdefault(point_target(reference), []).append(index)
    result = [None] * len(points)
    for target, indices in groups.items():
        frame = target_frame(session, target)
        inverse = construction.matrix(session.engine, frame, IDENTITY, relative=True)
        local = components.transformed(session.engine, [points[i] for i in indices], inverse)
        for index, value in zip(indices, local.tolist(), strict=True):
            result[index] = value
    return result


def target_frame(session, owner):
    if owner in session.document.registry.authored:
        from anthroforge.application.curve_sources import world

        return world(session.engine, session.document, owner)
    return entity_frame(session.engine, session.editable(owner))


def apply_points(editor, points):
    session, grouped = editor.controller.session, {}
    local = local_positions(editor, points)
    for (reference, _, _), value in zip(editor.drag_rows, local, strict=True):
        if reference["part"] in DIRECT_POINTS:
            DIRECT_POINTS[reference["part"]](session, reference, value)
        else:
            key = (reference["owner"], reference["curve"], reference["point"])
            grouped.setdefault(key, {})[reference["part"]] = value
    for (entity, curve, point), options in grouped.items():
        update_curve_point(session, entity, curve, point, options)


def update_curve_point(session, entity, curve, point, options):
    if entity in session.document.registry.construction:
        session.command("curve.point.update", curve=curve, point=point, **options)
    else:
        session.command("point.update", entity=entity, curve=curve, point=point, **options)


def update_tissue_control(session, reference, value):
    session.command(
        "tissue.inflation",
        target=reference["owner"],
        part=reference["piece"],
        side=reference["side"],
        changes=dict(control=value),
    )


DIRECT_POINTS = {"tissue_control": update_tissue_control}
