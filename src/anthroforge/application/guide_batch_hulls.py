"""Whole-hull authoring. The empty group selects automatic components."""
from dataclasses import replace
from uuid import uuid4

from anthroforge.core.guide_batches import Assignment, HullPass

from . import guide_batch_operations as edits


def selected(session, batch_id):
    return edits.find(edits.config(session.document.guiding_surface).batches, batch_id)


def instances(doc, owners):
    rules = [r.rule for r in doc.mirrors.instances.values() if r.source in owners]
    return tuple(dict.fromkeys(["", *rules]))


def hulls(doc, batch):
    for k in batch.members:
        if k not in batch.memberships:
            for instance in instances(doc, (k,)):
                yield k, instance, (k,)
    for p in batch.passes:
        if p.members:
            for instance in instances(doc, p.members) if p.separate else ("",):
                yield p.id, instance, p.members


def remesh(session, batch_id, hull, instance="", group=""):
    batch = selected(session, batch_id)
    keys = {pair[:2] for pair in hulls(session.document, batch)}
    key = (hull, instance)
    if key not in keys and (group.strip() or not batch.group(*key)):
        raise ValueError("Choose a complete hull in this batch.")
    rows = tuple(r for r in batch.groups if (r.hull, r.instance) != (hull, instance))
    if group.strip():
        rows += (Assignment(hull, instance, group.strip()),)
    edits.save(session, replace(batch, groups=rows))
    return batch.id


def expanded(doc, batch, item, owners):
    for k in owners:
        for instance in instances(doc, (k,)):
            group = batch.group(item.id, instance if item.separate else "")
            if group:
                yield Assignment(k, instance, group)


def previous(doc, batch, item, instance):
    for hull, rule, owners in hulls(doc, batch):
        if not set(owners).intersection(item.members):
            continue
        shared = hull == item.id and not edits.find(batch.passes, hull).separate
        if shared or not item.separate or rule == instance:
            yield batch.group(hull, rule)


def merged(doc, batch, item, group):
    if not item.members:
        return
    for rule in instances(doc, item.members) if item.separate else ("",):
        choices = set(previous(doc, batch, item, rule))
        if len(choices) > 1 and group is None:
            raise ValueError("Choose a remeshing group or Automatic for the combined hull.")
        name = group.strip() if group is not None else next(iter(choices), "")
        if name:
            yield Assignment(item.id, rule, name)


def update(doc, batch, item, group=None, remove=False):
    old = next((p for p in batch.passes if p.id == item.id), None)
    released = set(old.members if old else ()) - set(item.members)
    groups = tuple(r for r in batch.groups if r.hull not in (*item.members, item.id))
    groups += tuple(expanded(doc, batch, old, released))
    if remove:
        passes = tuple(p for p in batch.passes if p.id != item.id)
    else:
        if old:
            passes = tuple(item if p.id == item.id else p for p in batch.passes)
        else:
            passes = (*batch.passes, item)
        groups += tuple(merged(doc, batch, item, group))
    return replace(batch, passes=passes, groups=groups)


def create(session, batch_id, label, members=(), separate=False, group=None):
    batch = selected(session, batch_id)
    item = HullPass(str(uuid4()), label.strip(), tuple(members), separate)
    if batch.memberships.keys() & set(members):
        raise ValueError("Remove the member from its current pass first.")
    edits.save(session, update(session.document, batch, item, group))
    return item.id


def configure(session, batch_id, pass_id, members=None, separate=None, group=None, label=None):
    batch = selected(session, batch_id)
    old = edits.find(batch.passes, pass_id)
    keys = old.members if members is None else tuple(members)
    if (set(keys) - set(old.members)) & batch.memberships.keys():
        raise ValueError("Remove the member from its current pass first.")
    item = replace(old, members=keys, separate=old.separate if separate is None else separate,
                   label=old.label if label is None else label.strip())
    edits.save(session, update(session.document, batch, item, group))


def delete(session, batch_id, pass_id):
    batch = selected(session, batch_id)
    item = edits.find(batch.passes, pass_id)
    edits.save(session, update(session.document, batch, replace(item, members=()), remove=True))
