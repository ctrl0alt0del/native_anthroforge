"""Read models for the tree chooser and the guide settings editor."""
from dataclasses import asdict

from anthroforge.core import guide_batches as model
from anthroforge.core import skin_avbd_settings, skin_sources

from . import guide_batch_hulls, guide_pass_operations, skin_builder_configuration
from . import guide_batch_operations as edits


def options(session, member):
    doc = session.document
    entity = doc.index.entities.get(member)
    if not entity or not skin_sources.kind(entity):
        return {}
    guide = doc.guiding_surface
    current, item, keys = edits.transfer(guide, member, None)
    choices = [dict(id=b.id, label=b.label) for b in edits.config(guide).batches if b.id != current]
    return dict(current=current, choices=choices, label=entity.name, unit=item.label if item else "",
                dissolve=bool(item and not edits.standalone(doc, item)),
                names=[doc.entity(k).name for k in keys], expected=[current, item.id if item else "", *keys])


def copy_notice(doc, owner):
    from anthroforge.core.entities import descendants
    from anthroforge.core.guide_batch_copy import incomplete

    ids = descendants(doc.entities, owner)
    skipped = incomplete(edits.config(doc.guiding_surface).batches, ids)
    if skipped:
        names = ", ".join(b.label for b in skipped)
        return f"Skipped incomplete batches ({names}). Copied members use Follow Geometry."
    return ""


def label(doc, hull):
    return doc.object(hull).name


def hull_rows(doc, batch, config):
    labels = {p.id: p.label for p in batch.passes}
    for hull, rule, owners in guide_batch_hulls.hulls(doc, batch):
        name = labels.get(hull) or label(doc, hull)
        if rule:
            name += " · mirror " + (label(doc, rule) if rule in doc.index.entities else rule[:8])
        yield dict(hull=hull, instance=rule, label=name, group=batch.group(hull, rule),
                   density=guide_pass_operations.density(config, owners))


def missing_groups(batch, hulls):
    current = {(h["hull"], h["instance"]) for h in hulls}
    return [asdict(r) for r in batch.groups if (r.hull, r.instance) not in current]


def describe(doc, config, batch, applied):
    passes = [asdict(p) | dict(compatible=bool(edits.standalone(doc, p))) for p in batch.passes]
    combined = batch.memberships
    members = [dict(id=k, name=label(doc, k), combined=k in combined) for k in batch.members]
    hulls = list(hull_rows(doc, batch, config))
    previous = next((p for p in applied.batches if p.id == batch.id), None)
    density = guide_pass_operations.density
    pending = previous != batch or any(
        density(config, [k]) != density(applied, [k]) for k in batch.members
    )
    return dict(id=batch.id, label=batch.label, preset=batch.preset, pending=pending,
                modified=batch.surface != model.preset(batch.preset), surface=asdict(batch.surface),
                members=members, passes=passes, hulls=hulls, missing=missing_groups(batch, hulls),
                groups=sorted({r.group for r in batch.groups}))


def summary(session):
    doc = session.document
    guide = doc.guiding_surface
    config = edits.config(guide)
    applied = skin_avbd_settings.decode(skin_builder_configuration.automatic(guide))
    rows = [describe(doc, config, batch, applied) for batch in config.batches]
    present = {b.id for b in config.batches}
    removed = [b.label for b in applied.batches if b.id not in present]
    return dict(batches=rows, removed_batches=removed)


def list_batches(session):
    return summary(session)["batches"]
