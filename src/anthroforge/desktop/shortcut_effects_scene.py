"""Presentation-only influence masks for the selected shortcut."""

from anthroforge.application import shortcut_effects


def snapshot(view):
    session = view.controller.session
    shortcut = view.editor.selected()
    direct = {r.target for r in shortcut_effects.direct(shortcut)}
    affected = {p.owner for p in shortcut_effects.affected(session, shortcut)}
    colors = {key: "#ffc46b" if key in direct else "#67cee8" for key in affected}
    return dict(colors=colors, shown=True)


def publishing(controller, key):
    record = controller.session.shortcut_observation.latest.get(key)
    owners = {p.owner for p in record.ports} if record else set()
    for model in (controller.render_model, controller.path_model):
        if any(r["id"] in owners for r in model.pending):
            return True
        if any(r["id"] in owners and not r["active"] for r in model.rows):
            return True
    return False
