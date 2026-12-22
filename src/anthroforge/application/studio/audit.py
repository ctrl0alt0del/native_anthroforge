"""Acceptance checks on actual app geometry, independent of fitting error."""
from anthroforge.core import guide_support, skin_sources

from .. import (
    guide_contributions,
    guide_layers,
    guide_overlap,
    guide_tissue_constraints,
    outer_guide,
    skin_avbd_capture,
    skin_capture,
    skin_jobs,
)
from ..construction_policy import revisions
from .calibration import check


def earlier(stage, support):
    guide = stage.document.guiding_surface
    prefix = guide.layers[:guide.index(support)+1]
    keys = next(row.sources for row in reversed(prefix) if row.enclosure)
    for source in skin_sources.contributors(stage.document):
        if source.kind == "SCP" and (not keys or skin_avbd_capture.identity(source) in keys):
            yield skin_capture.surface(stage.engine, stage.document, stage.resources, source)


def penetrations(stage, target, cancel):
    doc = stage.document
    support = guide_support.support(doc, doc.object(target))
    layer = doc.guiding_surface.layer(support)
    rows = guide_contributions.for_layer(stage.engine, doc, stage.resources, layer, cancel.handle)
    bones = list(earlier(stage, support))
    found = []
    for row in rows:
        check(cancel)
        if row.owner == target:
            vertices, faces = guide_overlap.closed_geometry(row)
            found.extend(guide_tissue_constraints.intersections(doc, bones, vertices, faces, row.key))
    return found


def publish_guide(stage, support, cancel):
    doc = stage.document
    guide = doc.guiding_surface
    target = guide.layers[guide.index(support)+1]
    check(cancel)
    result = outer_guide.evaluate(stage.engine, doc, stage.resources, cancel.handle, target.id)
    return retain(stage, target, result)


def retain(stage, target, result):
    doc = stage.document
    reads = revisions(doc, guide_layers.inputs(doc, target.id))
    outputs = {target.output: result}
    stages = skin_jobs.accepted_stages(doc, outputs, reads)
    skin_jobs.retain_resources(stage, outputs, stages)
    update = skin_jobs.checkpoint_update(stage, outputs, stages, reads, "")
    stage.document = skin_jobs.merge(doc, stages, update=update)
    return result
