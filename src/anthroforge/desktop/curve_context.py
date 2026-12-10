"""One editor context for standalone curves and curves presented through a consumer."""

from dataclasses import replace

from anthroforge.application.curve_edit_state import current
from anthroforge.core.construction import Curve
from anthroforge.core.entities import IDENTITY, SCP


def owner(editor):
    session = editor.controller.session
    item = session.document.registry.records.get(editor.controller.selection)
    return item if isinstance(item, SCP) else current(session, item)


def curves(editor):
    item = owner(editor)
    return (replace(item, matrix=IDENTITY),) if isinstance(item, Curve) else ()


def frame(session, item, curve=None):
    from anthroforge.application.component_buffers import curve_frame

    return curve_frame(session, item, curve)


def command(editor, operation, arguments):
    selected = editor.controller.selection
    item = editor.controller.session.document.registry.construction.get(selected)
    if not isinstance(item, Curve):
        return editor.controller.run(operation, arguments)
    return editor.controller.run(*standalone(operation, arguments))


def standalone(operation, arguments):
    names = {
        "point.update": "curve.point.update",
        "point.insert": "curve.point.insert",
        "point.remove": "curve.point.remove",
        "curve.split": "curve.subdivide",
        "curve.update": "curve.edit",
    }
    if operation not in names:
        raise ValueError("This operation requires a primitive consumer.")
    return names[operation], {key: value for key, value in arguments.items() if key != "entity"}
