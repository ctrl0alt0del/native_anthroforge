"""Build a private effective guide for docking, clipping, replay and export."""
import json

import igl
import numpy as np
from anthroforge.application.mesh_fit import checkpoint
from igl.copyleft import cgal
from quality import volume

from anthroforge.application import (
    guide_attachment_audit,
    skeletal_volumes,
    skin_assets,
    skin_avbd_capture,
    skin_capture,
)
from anthroforge.application.assets import Asset
from anthroforge.application.skin_draft_build import DraftRequest
from anthroforge.core import skin_sources
from anthroforge.core.preferences import DEFAULT_SCP_THICKNESS
from anthroforge.native import topology

from . import bridges


def catalogue(doc, layers):
    names = {e.id: e.name for e in doc.entities}
    for row in layers:
        keys = doc.guiding_surface.layer(row['id']).sources
        yield [dict(id=k, name=label(names, k)) for k in keys]


def label(names, key):
    if key.startswith('mirror/'):
        return 'Mirror of '+names[key.split('/')[-1]]
    return names[key]


def private_resources(session, layer, mesh):
    resources = session.resources.snapshot()
    stage = layer.stage
    resources.meshes[stage.asset] = Asset(mesh, 'Fill Region', '', 1., False)
    # The original face indices and their contributor masks no longer apply.
    resources.skin[stage.data] = skin_assets.create({}, {})
    return resources


def capture(session, row):
    doc, engine, resources = session.document, session.engine, session.resources
    items = (skin_capture.surface(engine, doc, resources, s)
             for s in skin_sources.contributors(doc) if s.kind == 'SCP')
    table = {skin_avbd_capture.identity(r.identity): r for r in items}
    snap = skin_avbd_capture.capture_rows(engine, [table[k] for k in row.sources], 0)
    metadata = json.loads(resources.skin[row.stage.data].metadata)
    minimum = metadata.get('scp_minimum_thickness', DEFAULT_SCP_THICKNESS)
    return DraftRequest(engine, doc, resources, 0, snap, None, skeletal=True,
                        minimum_thickness=minimum, checkpoint_stage=row.stage)


def physical(request):
    for key, record in skin_avbd_capture.indexed_surfaces(request.capture).items():
        _, v, f, start = skeletal_volumes.source_volume(request, record)
        yield key, v[np.unique(f)-start]*1000


def prepare(request, data):
    v, f = data
    raw = request.engine.create_mesh(v/1000, f.ravel(), np.arange(0, f.size+1, 3))
    mesh = topology.finalize(raw, None, 0)
    guide_attachment_audit.run(request, mesh)
    return mesh


def exterior(guide, original):
    v, f = guide
    distances = igl.point_mesh_squared_distance(v[f].mean(1), *original)[0]
    faces = f[distances > 1e-10]
    if not len(faces):
        raise ValueError('No exposed fill. Adjust the groups or section.')
    ids, local = np.unique(faces, return_inverse=True)
    return v[ids], local.reshape(-1, 3)


def construct(session, layer, original, fill):
    doc = session.document
    row = doc.guiding_surface.layer(layer['id'])
    request = capture(session, row)
    result = bridges.build(original, fill, dict(physical(request)))
    mesh = prepare(request, result)
    data = (mesh.array(0)*1000, mesh.array(3).astype(np.int64))
    added = round((volume(*data)-volume(*original))/1000, 3)
    return dict(fill=fill, resources=private_resources(session, row, mesh),
                originalGuide=original, addedMl=added, bridge=exterior(data, original))


def resolve(session, state, layer, fill):
    key = checkpoint.target(session, layer['id'])
    if fill is None:
        return key, {}
    if state.get('layer') == layer and state.get('fill') == fill:
        fields = ('fill', 'resources', 'originalGuide', 'addedMl', 'bridge')
        return key, {k: state[k] for k in fields}
    mesh = checkpoint.surface(session.resources, key)
    return key, construct(session, layer, (mesh.v*1000, mesh.f), fill)


def tissue_contacts(request, surface):
    v, f = surface
    names = {e.id: e.name for e in request.document.entities}
    for key, record in skin_avbd_capture.indexed_surfaces(request.capture).items():
        _, points, faces, start = skeletal_volumes.source_volume(request, record)
        bone = points*1000
        if (v.min(0) > bone.max(0)).any() or (v.max(0) < bone.min(0)).any():
            continue
        triangles = faces.astype(np.int64)-start
        pairs = cgal.intersect_other(v, f, bone, triangles, detect_only=True)[0]
        if len(pairs):
            yield dict(id=key, name=label(names, key), pairs=len(pairs))


def protect(session, state, final):
    row = session.document.guiding_surface.layer(state['layer']['id'])
    result = (final, state['guide'][1])
    request = capture(session, row)
    prepare(request, result)
    bridges.guard(bridges.solid_mesh(*result), state['fill'].get('openings', []))
    return list(tissue_contacts(request, state['surface']))
