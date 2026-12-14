"""Atomic edits of the pending layer-zero recipe."""
from dataclasses import replace
from uuid import uuid4

from anthroforge.core import guide_batches as model
from anthroforge.core import guide_passes, skin_sources

from . import skin_avbd_configuration as avbd
from . import skin_builder_configuration as builders
from . import skin_configuration_operations


def config(guide):
    return builders.decode(guide, "AVBD")


def find(items, key):
    for item in items:
        if item.id == key:
            return item
    raise ValueError("That batch or combined pass no longer exists.")


def edit(guide, selected, passes):
    if selected == config(guide) and passes == guide.combined_passes:
        return guide
    baseline = guide.migration_draft
    if not (guide.applied_draft or baseline):
        baseline = guide.draft_settings.configuration("AVBD")
    prior = guide.prior_passes
    if passes != guide.combined_passes and prior is None:
        prior = guide.combined_passes
    if passes == prior:
        prior = None
    authored = builders.store(guide, "AVBD", selected)
    return replace(authored, migration_draft=baseline, combined_passes=passes, prior_passes=prior)


def install(session, selected, passes=None):
    doc = session.document
    guide = doc.guiding_surface
    updated = edit(guide, selected, guide.combined_passes if passes is None else passes)
    if updated != guide:
        skin = skin_configuration_operations.changed(doc.skin, updated)
        session.replace_document(guiding_surface=updated, skin=skin)


def save(session, batch):
    old = config(session.document.guiding_surface)
    rows = tuple(batch if b.id == batch.id else b for b in old.batches)
    install(session, replace(old, batches=rows))


def configure(session, batch_id, label=None, preset=None, surface=None):
    batch = find(config(session.document.guiding_surface).batches, batch_id)
    if preset is not None:
        batch = replace(batch, preset=preset, surface=model.preset(preset))
    if label is not None:
        batch = replace(batch, label=label.strip())
    if surface:
        if set(surface) - model.Surface.__dataclass_fields__.keys():
            raise ValueError("Unknown guide mesh setting.")
        batch = replace(batch, surface=replace(batch.surface, **surface))
    save(session, batch)
    return batch.id


def source(guide, owner):
    batch = model.membership(config(guide).batches).get(owner)
    if batch:
        return batch.id, batch.memberships.get(owner)
    item = guide_passes.membership(guide.combined_passes).get(owner)
    if item:
        return "", model.HullPass(item.id, item.label, item.member_ids, parent=item.parent_id)
    return "", None


def transfer(guide, owner, expected):
    old, item = source(guide, owner)
    keys = item.members if item else (owner,)
    stamp = [old, item.id if item else "", *keys]
    if expected is not None and expected != stamp:
        raise ValueError("The assignment changed. Choose the batch again.")
    return old, item, keys


def follow(session, selected, owners):
    for k in owners:
        if skin_sources.kind(session.editable(k)) != "SCP":
            raise ValueError("Choose an SCP with geometry.")
        selected = avbd.configure_contributor(selected, k, {"build_mode": "FOLLOW"})
    return selected


def assign(session, member, batch_id, expected=None):
    move(session, member, batch_id, expected, config(session.document.guiding_surface))


def receive(target, owners, item):
    passes = target.passes
    if item:
        name = guide_passes.available_name(item.label, {p.label for p in passes})
        passes += (replace(item, label=name),)
    return replace(target, members=target.members + owners, passes=passes)


def move(session, member, batch_id, expected, selected):
    guide = session.document.guiding_surface
    old, item, owners = transfer(guide, member, expected)
    target = find(selected.batches, batch_id)
    if old == batch_id:
        return
    moved = (item.id,) if item else ()
    passes = tuple(p for p in guide.combined_passes if p.id not in moved)
    after = receive(target, owners, item)
    rows = tuple(after if b == target else model.without(b, owners, moved) if b.id == old else b
                 for b in selected.batches)
    install(session, replace(follow(session, selected, owners), batches=rows), passes)


def create(session, label, member="", preset="General", expected=None):
    current = config(session.document.guiding_surface)
    batch = model.Batch(str(uuid4()), label.strip(), preset=preset, surface=model.preset(preset))
    selected = replace(current, batches=(*current.batches, batch))
    if member:
        move(session, member, batch.id, expected, selected)
    else:
        install(session, selected)
    return batch.id


def detach(guide, owner):
    old = config(guide)
    rows = tuple(model.without(b, {owner}) if owner in b.members else b for b in old.batches)
    return edit(guide, replace(old, batches=rows), guide.combined_passes)


def standalone(doc, item):
    parents = {doc.entity(k).parent for k in item.members}
    parent = next(iter(parents)) if len(parents) == 1 else ""
    if not item.members and item.parent in doc.index.entities:
        parent = item.parent
    if parent and not item.separate:
        return guide_passes.CombinedPass(item.id, parent, item.label, item.members)
    return None


def restore(doc, items):
    passes = list(doc.guiding_surface.combined_passes)
    incoming = [entry for item in items if (entry := standalone(doc, item))]
    for entry in incoming:
        used = {p.label for p in passes if p.parent_id == entry.parent_id}
        reserved = {
            p.label for p in incoming if p.parent_id == entry.parent_id and p.id != entry.id
        }
        name = guide_passes.available_name(entry.label, used | reserved)
        passes.append(replace(entry, label=name))
    return tuple(passes)


def release(session, member, expected=None):
    doc = session.document
    guide = doc.guiding_surface
    key, item, owners = transfer(guide, member, expected)
    selected = config(guide)
    old = find(selected.batches, key)
    moved = (item.id,) if item else ()
    rows = tuple(model.without(b, owners, moved) if b == old else b for b in selected.batches)
    passes = restore(doc, (item,) if item else ())
    install(session, replace(follow(session, selected, owners), batches=rows), passes)


def delete(session, batch_id, expected=None):
    doc = session.document
    selected = config(doc.guiding_surface)
    batch = find(selected.batches, batch_id)
    if expected is not None and expected != list(batch.members):
        raise ValueError("Batch membership changed. Review its members again.")
    rows = tuple(b for b in selected.batches if b != batch)
    passes = restore(doc, batch.passes)
    install(session, replace(follow(session, selected, batch.members), batches=rows), passes)
