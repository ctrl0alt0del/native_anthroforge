"""Snapshot evaluated witnesses before superseded checkpoint instances leave the plan."""
from dataclasses import replace

from anthroforge.core import guide_support
from anthroforge.core.guiding_surface import ROOT, DetachedSupport
from anthroforge.core.tissues import TissueVCP


def attached(document, item, key):
    if isinstance(item, TissueVCP):
        return guide_support.support(document, item) == key
    return guide_support.on_layer(item, key) or getattr(item, "support_layer", "") == key


def detach(document, resources, key):
    items = [obj for obj in document.objects if attached(document, obj, key)]
    if not items:
        return None
    captured = []
    for item in items:
        if values := landmarks(document, resources, item, key):
            captured.append((item.id, tuple(tuple(map(float, p)) for p in values)))
    return DetachedSupport(key, tuple(i.id for i in items), tuple(captured))


def change(document, resources, rows, incomplete=False):
    guide = document.guiding_surface
    if incomplete:
        rows = partial_rows(guide, rows)
    retained = {r.id for r in rows}
    removed = [r.id for r in guide.layers if r.id not in retained and r.stage.asset]
    detached = tuple(o for key in removed if (o := detach(document, resources, key)))
    active = guide.active if guide.active in retained else ""
    if guide.active == ROOT and rows[0].id != ROOT and not incomplete:
        active = rows[-1].id
    return replace(guide, layers=rows, active=active, orphans=guide.orphans + detached,
                   incomplete=incomplete)


def publish_displacement(document, resources, target, stage, members):
    guide = document.guiding_surface
    i = guide.index(target)
    parent = guide.layers[i-1]
    identity = stage.construction_generation
    reads = tuple(rename_members(r, target, identity) for r in stage.inputs)
    step = replace(guide.layers[i], id=identity, action="tissue/"+parent.id, sources=members,
                   predecessor=parent.id, count=parent.count, stage=replace(stage, inputs=reads))
    tail = guide.layers[i+1:]
    step = replace(step, transported=identity == target)
    if not step.transported:
        tail = dependent_tail(tail)
    return change(document, resources, (*guide.layers[:i], step, *tail), guide.incomplete)


def rename_members(read, target, identity):
    if read.output != "guide_members_" + target:
        return read
    return replace(read, output="guide_members_" + identity)


def orphaned_vcp(document):
    detached = {k for row in document.guiding_surface.orphans for k in row.objects}
    return any(isinstance(o, TissueVCP) and o.id in detached for o in document.objects)


def without_empty(doc, resources):
    from . import guide_layers

    guide = doc.guiding_surface
    remaining = [guide.layers[0]]
    for parent, row in zip(guide.layers, guide.layers[1:], strict=False):
        if row.enclosure or row.fill or (parent == remaining[-1] and guide_layers.tissues(doc, parent.id)):
            remaining.append(row)
    if len(remaining) != len(guide.layers):
        guide = change(doc, resources, tuple(remaining), guide.incomplete)
    orphans = tuple(kept for o in guide.orphans if (kept := retain(o, doc.registry.records)))
    return replace(guide, orphans=orphans)


def remove_empty(session):
    guide = without_empty(session.document, session.resources)
    if guide != session.document.guiding_surface:
        session.replace_document(guiding_surface=guide)


def retain(orphan, keys):
    live = tuple(k for k in orphan.objects if k in keys)
    points = tuple(p for p in orphan.positions if p[0] in keys)
    return replace(orphan, objects=live, positions=points) if live else None


def landmarks(doc, resources, item, key):
    from . import guide_correspondence, guide_move_candidate

    if guide_support.witnesses(item):
        return tuple(guide_move_candidate.positions(doc, resources, item, 0).values())
    stage = doc.guiding_surface.layer(key).stage
    return tuple(guide_correspondence.resolve(stage, resources, b.guide).position
                 for b in getattr(item, "bindings", ())
                     if getattr(b, "guide", None) and b.target == key)


def dependent_tail(rows):
    for i, row in enumerate(rows):
        if row.enclosure:
            return rows[i:]
    return ()


def incomplete_final(document):
    from anthroforge.core import skin_sources

    guide = document.guiding_surface
    if guide.incomplete or orphaned_vcp(document):
        return True
    detached = {key for o in guide.orphans for key in o.objects}
    if not detached:
        return False
    flow = {item.owner for item in skin_sources.guides(document)}
    return bool(flow.intersection(detached))


def partial_rows(guide, rows):
    """A failed extension cannot retire the accepted support it would have replaced."""
    done = {r.action for r in rows if r.enclosure}
    accepted = {r.id for r in rows}
    remaining = []
    for old in guide.layers:
        if old.id in accepted or old.action in done or not old.stage.asset:
            continue
        if not old.action or (not old.enclosure and old.predecessor not in accepted):
            continue
        remaining.append(old)
        accepted.add(old.id)
    return (*rows, *remaining)
