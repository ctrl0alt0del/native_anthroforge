"""A transported drawing instance keeps its material domain, not a stale restart."""
from dataclasses import replace
from uuid import uuid4

from . import guide_attachment_transport as transport
from . import guide_layers, guiding_surface, skin_avbd_capture, skin_evaluation
from .guide_instances import Snapshot
from .skin_draft_build import DraftRequest
from .skin_results import ComputedStage


def transport_sequence(engine, doc, resources, cancel, minimum, method, work=None):
    capture = guiding_surface.capture(engine, doc, resources, cancel.handle)
    table = {skin_avbd_capture.identity(r.identity): r for r in capture.sources}
    base = DraftRequest(engine, doc, resources, cancel.handle, capture, None, True, minimum, method,
                        transport=work)
    snapshots = ordered_steps(base, table, cancel)
    result = terminal_result(snapshots, resources)
    return {"scp_guide": result}


def ordered_steps(base, table, cancel):
    doc = base.document
    snapshots = []
    waiting = changed = False
    for i, row in enumerate(doc.guiding_surface.layers):
        if not row.enclosure:
            waiting |= changed or not guide_layers.valid_step(doc, base.resources, i, row)
        if row.enclosure and not waiting and not guide_layers.valid_step(doc, base.resources, i, row):
            snapshots.append(transport_step(base, table, row, cancel))
            changed = True
        else:
            snapshots.append(Snapshot(row, None, None, None))
    return snapshots


def terminal_result(snapshots, resources):
    terminal = next(s for s in reversed(snapshots) if s.checkpoint.enclosure)
    stage = terminal.checkpoint.stage
    mesh = terminal.mesh or resources.meshes[stage.asset].mesh
    data = terminal.data or resources.skin[stage.data]
    return ComputedStage(mesh, data, sequence=tuple(snapshots),
        construction_generation=terminal.checkpoint.id)


def transport_step(base, table, row, cancel):
    sources = tuple(table[key] for key in row.sources)
    capture = skin_avbd_capture.capture_rows(base.engine, sources, base.cancel)
    scene = skin_evaluation.prepare_scene(base.engine, capture.geometry, base.cancel)
    try:
        request = replace(base, capture=capture, scene=scene, checkpoint_stage=row.stage)
        asset = base.resources.skin[row.stage.attachment]
        updated = transport.result(request, asset, cancel)
        return snapshot(row, updated)
    finally:
        scene.close()


def snapshot(row, result):
    stage = replace(row.stage, asset=str(uuid4()), data=result.data.digest,
                    attachment=result.attachment.digest, revision=row.stage.revision+1)
    return Snapshot(replace(row, stage=stage, transported=True), result.mesh, result.data,
        result.attachment)
