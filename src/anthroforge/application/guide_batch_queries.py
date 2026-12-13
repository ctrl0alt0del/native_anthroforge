"""Read models for the tree chooser and the guide settings editor."""
from dataclasses import asdict

from anthroforge.core import guide_batches as model, skin_avbd_settings, skin_sources
from . import guide_batch_hulls, guide_batch_operations as edits
from . import guide_pass_operations, skin_builder_configuration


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


def describe(doc, config, batch, applied):
    passes = [asdict(p) | dict(compatible=bool(edits.standalone(doc, p))) for p in batch.passes]
    members = [dict(id=k, name=label(doc, k), combined=k in batch.memberships) for k in batch.members]
    hulls = list(hull_rows(doc, batch, config))
    previous = next((p for p in applied.batches if p.id == batch.id), None)
    pending = previous != batch or any(guide_pass_operations.density(config, [k]) !=
                                       guide_pass_operations.density(applied, [k]) for k in batch.members)
    return dict(id=batch.id, label=batch.label, preset=batch.preset, pending=pending,
                modified=batch.surface != model.preset(batch.preset), surface=asdict(batch.surface),
                members=members, passes=passes, hulls=hulls, groups=sorted({r.group for r in batch.groups}))


def list_batches(session):
    doc = session.document
    guide = doc.guiding_surface
    config = edits.config(guide)
    applied = skin_avbd_settings.decode(skin_builder_configuration.automatic(guide))
    return [describe(doc, config, batch, applied) for batch in config.batches]
