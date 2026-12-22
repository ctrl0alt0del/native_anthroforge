"""A shared, non-physical Fill Region stage, before the peer displacement stage."""
import json
from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

import igl
import numpy as np
from scipy.spatial import cKDTree

from anthroforge.core.guiding_surface import GuideCheckpoint

from .. import guide_attachment_capture, guide_correspondence, guide_layers, skin_assets
from ..skin_results import ComputedStage
from . import audit, bridges, support


def canonical(config):
    if set(config)-{'groups', 'links', 'openings'}:
        raise ValueError('Use SCP groups or chains and optional intermediate sections.')
    groups = []
    for row in config['groups']:
        if set(row)-{'sources', 'cut'}:
            raise ValueError('Fill contributors must be existing SCPs.')
        groups.append(dict(row, sources=sorted(row['sources'])))
    return json.dumps(dict(config, groups=groups), allow_nan=False, sort_keys=True, separators=(',', ':'))


def requested(guide, key, config):
    parent = guide.layer(key)
    offset = guide.index(key)+1
    rest = guide.layers[offset:]
    existing = rest[0] if rest and rest[0].fill else None
    recipe = canonical(config)
    if existing and recipe in existing.fills:
        return guide, existing
    fills = tuple(sorted((*(existing.fills if existing else ()), recipe)))
    step = GuideCheckpoint(uuid4().hex, kind='FILL', predecessor=key, fills=fills,
                           action='fill/'+key, count=parent.count)
    tail = rest[1:] if existing else rest
    return replace(guide, layers=(*guide.layers[:offset], step, *tail)), step


def request(stage, key, config, cancel):
    before = stage.document.guiding_surface
    guide_layers.require_assignable(stage.document, stage.resources, key)
    guide, row = requested(before, key, config)
    if guide is before and guide_layers.current(stage.document, stage.resources, row.id):
        return row
    stage.replace_document(guiding_surface=guide)
    output = compute(stage.engine, stage.document, stage.resources, cancel.handle, row.id)
    audit.retain(stage, row, output)
    guide_layers.require_assignable(stage.document, stage.resources, row.id)
    return stage.document.guiding_surface.layer(row.id)


def compute(engine, doc, resources, cancel, target):
    guide = doc.guiding_surface
    row = guide.layer(target)
    parent = guide_layers.parent(doc, target)
    base = next(r for r in reversed(guide.layers[:guide.index(target)]) if r.enclosure)
    ctx = SimpleNamespace(engine=engine, document=doc, resources=resources)
    request = support.capture(ctx, base, cancel)
    if row.stage.attachment:
        return transport(request, row, parent)
    return construct(request, row, parent)


def construct(request, row, parent):
    resources = request.resources
    mesh = resources.meshes[parent.stage.asset].mesh
    original = mesh.array(0)*1000, mesh.array(3).astype(np.int64)
    result = build(original, row.fills, dict(support.physical(request)))
    validated = support.prepare(request, result)
    data = payload(resources.skin[parent.stage.data], row, original, result)
    attachment = guide_attachment_capture.capture(request, validated, data)
    return ComputedStage(validated, data, construction_generation=row.id, attachment=attachment)


def transport(request, row, parent):
    from anthroforge.native.mesh import NativeCancellation

    from .. import guide_attachment_transport as motion
    from .. import skin_evaluation

    scene = skin_evaluation.prepare_scene(request.engine, request.capture.geometry, request.cancel)
    asset = request.resources.skin[row.stage.attachment]
    cancel = NativeCancellation.event(request.cancel)
    try:
        work = replace(request, checkpoint_stage=row.stage, scene=scene)
        return motion.result(work, asset, cancel)
    finally:
        scene.close()


def build(original, fills, sources):
    result = original
    for recipe in fills:
        result = bridges.build(result, json.loads(recipe), sources)
    for recipe in fills:
        bridges.guard(bridges.solid_mesh(*result), json.loads(recipe).get('openings', ()))
    return result


def contributors(root, row, original, result):
    v, f = result
    gap, parent, _ = igl.point_mesh_squared_distance(v[f].mean(1), *original)
    labels = root.arrays['face_contributors'][parent].copy()
    names = guide_correspondence.sources(root.metadata)
    mask = np.zeros(labels.shape[1], dtype=np.uint64)
    for recipe in row.fills:
        for group in json.loads(recipe)['groups']:
            for key in group['sources']:
                index = names.index(key)
                mask[index//64] |= np.uint64(1 << (index%64))
    labels[gap > 1.e-10] = mask
    return labels


def ancestry(root, original, result):
    v = result[0]
    dist, ids = cKDTree(original[0]).query(v)
    kept = dist < 1.e-9
    if len(np.unique(ids[kept])) != kept.sum():
        raise ValueError("The fill seam has ambiguous parent vertices.")
    origins = np.zeros((len(v),4), dtype='<u8')
    origins[:, 1:] = (v/1000+0.).view('<u8')
    origins[kept] = root.arrays['vertex_origins'][ids[kept]]
    return dict(vertex_origins=origins, parent_vertices=np.where(kept, ids, -1))


def payload(root, row, original, result):
    labels = contributors(root, row, original, result)
    info = json.loads(root.metadata)
    meta = {k: info[k] for k in ('construction', 'guide_frame') if k in info}
    meta.update(kind='fill', fills=row.fills)
    return skin_assets.create(dict(face_contributors=labels, **ancestry(root, original, result)), meta)
