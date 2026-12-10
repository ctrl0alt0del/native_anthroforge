"""Curve and handle line preparation performed only when the authored revision changes."""

from anthroforge.native import construction, control_geometry

from . import curve_context


def curve_path(session, entity, curve):
    key = session.document.object(curve.id).result.asset
    if key not in session.resources.paths:
        return []
    samples = session.resources.paths[key].path.array()[:, :3]
    return control_geometry.polylines(
        session.engine, samples, curve_context.frame(session, entity, curve), curve.closed
    ).tolist()


def handle_lines(session, entity, curve):
    if curve.engine != "BEZIER":
        return []
    handles = construction.resolved_curve(session.engine, curve)
    triples = handles[:, [3, 4, 5, 0, 1, 2, 6, 7, 8]].reshape((-1, 3))
    frame = curve_context.frame(session, entity, curve)
    return control_geometry.polylines(session.engine, triples, frame, group=3).tolist()


def for_editor(editor):
    session, selected = editor.controller.session, editor.controller.selection
    if selected in session.document.index.controls:
        return [], {}
    entity, curves = curve_context.owner(editor), curve_context.curves(editor)
    if not editor.editing or not curves:
        return [], {}
    paths = {c.id: curve_path(session, entity, c) for c in curves}
    lines = [point for path in paths.values() for point in path]
    lines += [p for c in curves for p in handle_lines(session, entity, c)]
    return lines, paths if editor.category == "CURVE" else {}
