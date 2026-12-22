"""Read physical volumes from the selected checkpoint without changing its contributors."""
import json

import numpy as np

from anthroforge.application import (
    guide_attachment_audit,
    skeletal_volumes,
    skin_avbd_capture,
    skin_capture,
)
from anthroforge.application.skin_draft_build import DraftRequest
from anthroforge.core import skin_sources
from anthroforge.core.preferences import DEFAULT_SCP_THICKNESS
from anthroforge.native import topology


def catalogue(doc, layers):
    names = {e.id: e.name for e in doc.entities}
    for row in layers:
        keys = doc.guiding_surface.layer(row['id']).sources
        yield [dict(id=k, name=label(names, k)) for k in keys]


def label(names, key):
    if key.startswith('mirror/'):
        return 'Mirror of '+names[key.split('/')[-1]]
    return names[key]


def capture(session, row, cancel=0):
    doc, engine, resources = session.document, session.engine, session.resources
    items = (skin_capture.surface(engine, doc, resources, s)
             for s in skin_sources.contributors(doc) if s.kind == 'SCP')
    table = {skin_avbd_capture.identity(r.identity): r for r in items}
    snap = skin_avbd_capture.capture_rows(engine, [table[k] for k in row.sources], cancel)
    metadata = json.loads(resources.skin[row.stage.data].metadata)
    minimum = metadata.get('scp_minimum_thickness', DEFAULT_SCP_THICKNESS)
    return DraftRequest(engine, doc, resources, cancel, snap, None, skeletal=True,
                        minimum_thickness=minimum, checkpoint_stage=row.stage)


def physical(request):
    for key, record in skin_avbd_capture.indexed_surfaces(request.capture).items():
        _, v, f, start = skeletal_volumes.source_volume(request, record)
        yield key, v[np.unique(f)-start]*1000


def prepare(request, data):
    v, f = data
    raw = request.engine.create_mesh(v/1000, f.ravel(), np.arange(0, f.size+1, 3))
    mesh = topology.finalize(raw, None, request.cancel)
    guide_attachment_audit.run(request, mesh)
    return mesh
