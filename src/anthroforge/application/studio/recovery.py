"""Recover one source and all its consumers as part of a private construction draft."""
from dataclasses import replace
from uuid import uuid4

from anthroforge.core import guide_support
from anthroforge.core.membranes import DirectMembrane
from anthroforge.core.tissues import TissueVCP

from .. import (
    guide_correspondence,
    guide_paint,
    guide_retirement,
    membrane_elevation,
    membrane_geometry,
    membrane_input,
    object_revisions,
)
from ..assets import Asset
from . import audit, calibration, transaction
from .rebind import MaterialMap


def groups(doc, old):
    attached = [o for o in doc.objects if guide_retirement.attached(doc, o, old.id)]
    peers = [o for o in attached if isinstance(o, TissueVCP)]
    keys = {t.source for t in peers}
    for obj in attached:
        if isinstance(obj, DirectMembrane):
            if old.fill or obj.id in keys:
                yield obj, [t for t in peers if t.source == obj.id]
        elif not isinstance(obj, TissueVCP) and old.fill:
            raise ValueError(f"Move {obj.name} off this fill before extending it.")
    if any(not isinstance(doc.object(k), DirectMembrane) for k in keys):
        raise ValueError("Review non-Membrane sources on this checkpoint first.")


def recover(stage, before, old, new, cancel):
    pending = list(groups(before, old))
    if not pending:
        return
    mapping = MaterialMap(stage, old, new)
    for source, peers in pending:
        calibration.check(cancel)
        try:
            restore_group(stage, mapping, source, peers, cancel)
        except ValueError as error:
            raise ValueError(f"Repair {source.name} before accepting this fill. {error}") from error
    evaluate_peers(stage, pending, cancel)


def evaluate_peers(stage, pending, cancel):
    for _, peers in pending:
        for item in peers:
            transaction.evaluate(stage, item.id, cancel)
            if audit.penetrations(stage, item.id, cancel):
                raise ValueError(f"Recovered {item.name} intersects earlier support.")


def restore_group(stage, mapping, source, peers, cancel):
    mesh = stage.assets[source.result.asset].mesh
    try:
        preview = mapping.preview(source, mesh, cancel.handle)
        method, material = 'retained', None
    except ValueError:
        preview, method, material = alternative(stage, mapping, source, peers, cancel)
    record = install(stage, source, preview)
    binding = membrane_elevation.binding(stage.document, record, preview.mesh)
    for item in peers:
        if guide_support.witnesses(item):
            raise ValueError("Review guide-bound thickness corrections.")
        update_item(stage, item, binding, material)
    stage.recovered.append(dict(source=source.name, peers=len(peers), method=method))


def alternative(stage, mapping, source, peers, cancel):
    if source.attachments or source.arrows or any(t.fields for t in peers):
        raise ValueError("Review attachment, direction or painted material on the changed footprint.")
    if not any(t.placement or t.neutral for t in peers):
        return reclip(stage, mapping, source, cancel), 'rebound', None
    if len(peers) != 1 or peers[0].id not in stage.recipes:
        raise ValueError("The original material changed and no compatible session recipe is available.")
    state = replay(stage, mapping.row, source, peers[0], cancel)
    return state['preview'], 'replayed', state['material']


def reclip(stage, mapping, source, cancel):
    row = mapping.row
    hits = (guide_correspondence.resolve(row.stage, stage.resources, h, cancel.handle)
            for h in source.hits())
    moved = source.rebound(replace(hit, layer=row.id) for hit in hits)
    generation = guide_correspondence.generation(row.stage)
    surface = membrane_geometry.routed(mapping.mesh, moved, generation, cancel.handle)
    patch = membrane_geometry.clip(mapping.mesh, surface, cancel.handle)
    membrane_input.validate(patch, mapping.mesh)
    mesh = membrane_geometry.offset(patch, source.clearance_mm, cancel.handle)
    return guide_paint.Preview(row.stage.asset, surface, mesh)


def replay(stage, row, source, item, cancel):
    from . import service, workflow

    draft, options, original, outline = stage.recipes[item.id]
    require_compatible(source, item, outline, original, options)
    target = replace(draft.target, checkpoint=row.id, asset=row.stage.asset, revision=row.stage.revision)
    draft = replace(draft, target=target, result=(), selected=())
    if options.get('original'):
        draft = service.original_pose(draft)
    opts = {k: v for k, v in options.items() if k != 'fill'}
    result = workflow.calculate(stage.fork(), draft, opts, 'inflation', [], cancel)
    state = result[-1][1]
    if state['material']['law'] != item.parts[0].a.inflation:
        raise ValueError("The previous preset needs manual review.")
    return state


def require_compatible(source, item, outline, original, opts):
    if source.construction_revision != outline.construction_revision:
        raise ValueError("The outline has been edited since reconstruction.")
    for name in ('placement', 'neutral', 'parts', 'constraints', 'crop', 'reverse', 'both_sides'):
        if getattr(item, name) != getattr(original, name):
            raise ValueError("Replaying the recipe would discard Tissue edits.")
    edits = opts.get('elevation', {})
    if opts.get('saved') or opts.get('strokes') or edits.get('handles') or edits.get('seedHandles'):
        raise ValueError("Reconfirm the saved outline, strokes or elevation on the new material.")


def substitute(stage, record):
    objects = tuple(record if o.id == record.id else o for o in stage.document.objects)
    stage.replace_document(objects=objects)


def install(stage, source, preview):
    values = ('support_layer', 'guide_interior', 'loops', 'routes', 'face_selection', 'clearance_mm')
    update = replace(source, **{k: getattr(preview.surface, k) for k in values})
    updated = object_revisions.authored(source, update)
    substitute(stage, updated)
    key = str(uuid4())
    stage.assets[key] = Asset(preview.mesh, 'generated', '', 1., False)
    record = guide_paint.accepted_surface(stage.document, updated, key)
    substitute(stage, record)
    return record


def update_item(stage, item, binding, material):
    edits = {}
    for name in ('placement', 'neutral'):
        field = material[name] if material else getattr(item, name)
        if field:
            edits[name] = replace(field, binding=binding)
    substitute(stage, object_revisions.authored(item, replace(item, **edits)))
