"""Document edits and read models for combined guide extensions."""

from dataclasses import replace
from uuid import uuid4

from anthroforge.core import guide_passes as domain
from anthroforge.core import skin_avbd_settings, skin_source_policy, skin_sources

from . import guiding_surface, skin_builder_configuration


def find(guide, pass_id):
    for item in guide.combined_passes:
        if item.id == pass_id:
            return item
    raise ValueError("This combined Qhull pass no longer exists.")


def install(session, passes):
    guide = session.document.guiding_surface
    if passes != guide.combined_passes:
        session.replace_document(guiding_surface=replace(guide, combined_passes=passes))


def default_label(passes, parent):
    used = {p.label for p in passes if p.parent_id == parent}
    return next(f"Pass {i}" for i in range(1, len(used) + 2) if f"Pass {i}" not in used)


def create(session, parent, label=""):
    session.editable(parent)
    passes = session.document.guiding_surface.combined_passes
    name = label.strip() or default_label(passes, parent)
    if any(p.label == name and p.parent_id == parent for p in passes):
        raise ValueError("Choose a distinct pass name for this parent.")
    item = domain.CombinedPass(str(uuid4()), parent, name)
    install(session, (*passes, item))
    return item.id


def delete(session, pass_id):
    guide = session.document.guiding_surface
    item = find(guide, pass_id)
    session.editable(item.parent_id)
    install(session, tuple(p for p in guide.combined_passes if p.id != pass_id))


def updated(item, member, target):
    if item.id == target:
        return replace(item, member_ids=(*item.member_ids, member))
    return replace(item, member_ids=tuple(k for k in item.member_ids if k != member))


def assign(session, member, pass_id):
    entity = session.editable(member)
    guide = session.document.guiding_surface
    item = find(guide, pass_id)
    if item.parent_id != entity.parent:
        raise ValueError("Choose a direct child SCP with geometry.")
    if member in item.member_ids:
        return
    if reason := unavailable(session.document, entity):
        raise ValueError(reason)
    install(session, tuple(updated(p, member, pass_id) for p in guide.combined_passes))


def remove(session, member, pass_id):
    session.editable(member)
    guide = session.document.guiding_surface
    if member not in find(guide, pass_id).member_ids:
        raise ValueError("The SCP's pass assignment changed.")
    install(session, tuple(updated(p, member, None) for p in guide.combined_passes))


def unavailable(doc, entity):
    from . import guide_batch_operations as batches

    if batches.source(doc.guiding_surface, entity.id)[0]:
        return "Edit this SCP's combined pass inside its batch."
    if skin_sources.kind(entity) != "SCP":
        return "Only SCPs with geometry can join a pass."
    if skin_source_policy.route(skin_source_policy.resolve(doc, entity.id)) != "follow":
        return f"{entity.name} requires Follow geometry to join a combined pass."
    return ""


def options(session, member):
    doc = session.document
    entity = doc.index.entities.get(member)
    if not entity or not entity.parent:
        return dict(choices=[], current="", reason="")
    attached = [p for p in doc.guiding_surface.combined_passes if p.parent_id == entity.parent]
    current = next((p.id for p in attached if member in p.member_ids), "")
    choices = [dict(id=p.id, label=p.label, count=len(p.member_ids)) for p in attached]
    reason = unavailable(doc, entity) if attached else ""
    return dict(choices=choices, current=current, reason=reason)


def parent_path(doc, key):
    parts = []
    current = key
    while current:
        entity = doc.entity(current)
        parts.append(entity.name)
        current = entity.parent
    return " / ".join(reversed(parts)) + f" · {key[:8]}"


def parents(session):
    doc = session.document
    return [dict(id=e.id, label=parent_path(doc, e.id)) for e in doc.entities]


def density(config, ids):
    overrides = skin_avbd_settings.patch_densities(config)
    return max((overrides.get(k, config.patch_remesh_density) for k in ids), default=None)


def describe(doc, item, physical, layer):
    ids = set(item.member_ids)
    members = [dict(id=e.id, name=e.name) for e in doc.entities if e.id in ids]
    guide = doc.guiding_surface
    applied = skin_avbd_settings.decode(skin_builder_configuration.automatic(guide))
    pending = skin_avbd_settings.decode(guide.draft_settings.configuration("AVBD"))
    return dict(id=item.id, label=item.label, parent=item.parent_id, members=members,
                parent_name=parent_path(doc, item.parent_id), density=density(applied, ids),
                selected_density=density(pending, ids),
                physical=sum(r.owner in ids for r in physical),
                state=layer["state"] if ids else "empty", reason=layer["reason"] if ids else "")


def list_passes(session, parent=None, *, layer=None):
    doc = session.document
    passes = doc.guiding_surface.combined_passes
    if not passes:
        return []
    physical = guiding_surface.skeletal_sources(doc)
    layer = layer or guiding_surface.states(session)["checkpoints"][0]
    return [describe(doc, p, physical, layer) for p in passes
            if parent is None or p.parent_id == parent]
