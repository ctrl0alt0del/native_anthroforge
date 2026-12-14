"""Keep authored batches explicit through subtree edits, duplicates and imports."""
from dataclasses import replace
from uuid import NAMESPACE_URL, uuid5

from . import guide_batches, guide_chains, skin_avbd_settings


def retain_members(batches, keys):
    removed = guide_batches.membership(batches).keys() - keys
    if not removed:
        return batches
    return tuple(guide_batches.without(b, removed) for b in batches)


def retain_mirrors(batch, lost, live):
    owners = {p.id: p.members for p in batch.passes if p.separate}

    def keep(row):
        pairs = {(k, row.instance) for k in owners.get(row.hull, (row.hull,))}
        return not pairs.intersection(lost) or bool(pairs.intersection(live))

    groups = tuple(r for r in batch.groups if keep(r))
    return replace(batch, groups=groups) if groups != batch.groups else batch


def lost_scp_mirrors(before, after):
    if before.mirrors is after.mirrors or not before.mirrors.instances:
        return set()
    lost = before.mirrors.instances.keys() - after.mirrors.instances.keys()
    instances = (before.mirrors.instances[k] for k in lost)
    return {(m.source, m.rule) for m in instances if m.source in before.index.entities}


def reconcile_mirrors(before, after):
    lost = lost_scp_mirrors(before, after)
    if not lost:
        return after
    live = {(m.source, m.rule) for m in after.mirrors.instances.values()}
    guide = after.guiding_surface
    updated = reconcile(guide, lambda rows: tuple(retain_mirrors(b, lost, live) for b in rows))
    return replace(after, guiding_surface=updated) if updated != guide else after


def prune_record(record, retain):
    if not record or record.builder != "AVBD":
        return record
    selected = skin_avbd_settings.decode(record)
    batches = retain(selected.batches)
    if batches == selected.batches:
        return record
    return skin_avbd_settings.encode(replace(selected, batches=batches))


def reconcile(guide, retain):
    draft = guide.draft_settings
    record = draft.configuration("AVBD")
    selected = prune_record(record, retain)
    if selected != record:
        draft = draft.updated(selected)
    applied = guide.applied_draft
    if applied:
        applied = replace(applied, configuration=prune_record(applied.configuration, retain))
    return replace(guide, draft_settings=draft, applied_draft=applied,
                   migration_draft=prune_record(guide.migration_draft, retain))


def prune(guide, keys):
    return reconcile(guide, lambda batches: retain_members(batches, keys))


def complete(batch, ids):
    return bool(batch.members) and all(k in ids for k in batch.members) and all(
        not row.instance or row.instance in ids for row in batch.groups)


def incomplete(batches, ids):
    return [b for b in batches if set(b.members).intersection(ids) and not complete(b, ids)]


def copy_batch(batch, ids, used):
    anchor = ids[batch.members[0]]
    keys = {k: str(uuid5(NAMESPACE_URL, anchor + "/" + k)) for k in [batch.id, *(p.id for p in batch.passes)]}
    mapping = dict(ids) | keys
    passes = tuple(replace(p, id=keys[p.id], parent=ids.get(p.parent, ""),
                           members=tuple(ids[k] for k in p.members)) for p in batch.passes)
    groups = tuple(replace(r, hull=mapping[r.hull], instance=ids.get(r.instance, "")) for r in batch.groups)
    label = batch.label
    if label in used:
        label = next(f"{label} {n}" for n in range(2, len(used) + 3) if f"{label} {n}" not in used)
    used.add(label)
    return replace(batch, id=keys[batch.id], label=label, members=tuple(ids[k] for k in batch.members),
                   passes=passes, groups=groups, chains=guide_chains.remap(batch.chains, ids))


def merged(existing, source, ids):
    used = {b.label for b in existing.batches}
    added = tuple(copy_batch(b, ids, used) for b in source.batches if complete(b, ids))
    return existing.batches + added


def incoming(source, ids, only_batched=False):
    owners = guide_batches.membership(source.batches)
    rows = {r.owner: r for r in source.contributors if not only_batched or r.owner in owners}
    for k in owners.keys() & ids.keys():
        row = rows.get(k, skin_avbd_settings.AvbdContributor(k))
        rows[k] = replace(row, build_mode="FOLLOW")
    return tuple(replace(row, owner=ids[k]) for k, row in rows.items() if k in ids)
