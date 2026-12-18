"""Evaluate retained canonical guide points through the shared attachment executor."""

import json
from dataclasses import dataclass
from typing import Any

import numpy as np

from anthroforge.core.attachment_graph import Gathered, OffsetTransport, Source
from anthroforge.core.entities import IDENTITY
from anthroforge.native import (
    attachment_domains,
    attachment_executor,
    point_attachment_adapter,
    topology,
)

from . import (
    guide_attachment_capture,
    guide_attachment_motion,
    guide_buried_sources,
    guide_capture_upgrade,
    guide_kinetic_facade,
    guide_shape_quality,
    guiding_surface,
    skin_assets,
    skin_evaluation,
)
from .skin_avbd_capture import identity
from .skin_draft_build import DraftRequest
from .skin_results import ComputedStage


def grouped(guide):
    from anthroforge.core import skin_avbd_settings

    config = skin_avbd_settings.decode(guide.draft_settings.configuration("AVBD"))
    return guide.combined_passes or config.batches


def operation(document: Any, resources: Any) -> str:
    guide = document.guiding_surface
    pairs = zip(guide.layers, guide.layers[1:], strict=False)
    if guide.incomplete or any(b.enclosure and b.predecessor != a.id for a, b in pairs):
        return "build"
    stage = next(r.stage for r in reversed(guide.layers) if r.enclosure)
    if not stage.asset or (not stage.attachment and grouped(document.guiding_surface)):
        return "build"
    if not stage.attachment:
        return "transport"
    return attached_operation(document, resources, stage)


def attached_operation(document, resources, stage):
    if stage.attachment:
        info = json.loads(resources.skin[stage.attachment].metadata)
        if not matches_structure(document, info):
            return "build"
        if info["schema"] < 4 and not guide_capture_upgrade.available(resources.skin[stage.data]):
            return "build"
    applied = document.guiding_surface.applied_draft
    if applied and applied.configuration != document.guiding_surface.draft_settings.configuration():
        return "build"
    return "transport"


def matches_structure(document, info):
    expected = guide_attachment_capture.structure(document)
    if expected == info["structure"]:
        return True
    if "rigidrbf" in info or "configuration" not in info:
        return False
    # Before migration, captures stored chain rules only in the applied configuration.
    if info["configuration"] != guide_attachment_capture.configuration(document):
        return False
    return info["structure"] == guide_attachment_capture.structure(document, chains=False)


def definition(document: Any, resources: Any) -> Any:
    stage = document.guiding_surface.layers[0].stage
    if not stage.attachment or stage.attachment not in resources.skin:
        raise ValueError(
            "This guide has no retained attachments. Build the skeletal guide explicitly."
        )
    asset = resources.skin[stage.attachment]
    if json.loads(asset.metadata).get("schema") not in (1, 2, 3, 4):
        raise ValueError("Unsupported guide attachment definition.")
    return asset


def source(document: Any, current: Any, record: Any, reference: Any) -> Source:
    entity = document.entity(record["owner"])
    domain = attachment_domains.identity(current.mesh, attachment_domains.producer(entity))
    if domain != record["domain"]:
        raise ValueError(
            f"{entity.name}: SCP attachment domain changed; recapture/rebuild required."
        )
    key = record["key"]
    return Source(key, key + ":frame", current.mesh.array(0), IDENTITY, reference, domain)


def source_inputs(request: Any, info: Any, inverse: Any,
                  policy: OffsetTransport) -> tuple[tuple[Source, ...], dict[str, Any]]:
    current = {identity(row.identity): row for row in request.capture.sources}
    supports, frames = [], {}
    for record in info["sources"]:
        row = current[record["key"]]
        reference = record["frame"] if policy == OffsetTransport.SOURCE_AFFINE else IDENTITY
        support = source(request.document, row, record, reference)
        pose = inverse @ np.asarray(row.frame).reshape(4, 4)
        if policy == OffsetTransport.SOURCE_AFFINE:
            pose = pose @ np.linalg.inv(np.asarray(reference).reshape(4, 4))
        supports.append(support)
        frames[support.pose] = pose.ravel()
    return tuple(supports), frames


def gather(request: Any, asset: Any) -> tuple[Gathered, Any]:
    info = json.loads(asset.metadata)
    policy = OffsetTransport.RIGID
    if info["schema"] >= 3:
        policy = OffsetTransport[info["offset_transport"]]
    motion = guide_attachment_motion.common(request, asset, info)
    supports, frames = source_inputs(request, info, np.linalg.inv(motion), policy)
    graph = point_attachment_adapter.gather(frames, supports, binding_arrays(asset), policy)
    return graph, motion


def binding_arrays(asset: Any) -> Any:
    arrays = asset.arrays
    if json.loads(asset.metadata)["schema"] >= 2:
        return arrays
    count = len(arrays["vertices"])
    return dict(arrays) | dict(point_ids=np.arange(count), weights=np.ones(count),
                               references=arrays["vertices"])


def transported(request: Any, asset: Any, cancel: Any) -> Any:
    return resolved(request, asset, cancel, gather(request, asset))


def resolved(request: Any, asset: Any, cancel: Any, gathered: Any) -> Any:
    graph, motion = gathered
    keys = point_attachment_adapter.output_keys(len(asset.arrays["vertices"]))
    matrices, status = attachment_executor.outputs(graph, keys, cancel)
    if status.any():
        raise ValueError("Guide attachment resolution failed; accepted guide retained.")
    arrays = asset.arrays
    coordinates = guide_attachment_motion.apply(motion, matrices[:, [3, 7, 11]])
    topology_arrays = [arrays[key] for key in ("corners", "offsets", "triangles", "polygons")]
    return topology.restore(request.engine, [coordinates, *topology_arrays])


def result(request: Any, asset: Any, cancel: Any) -> ComputedStage:
    previous = request.resources.skin[request.support_stage.data]
    from .guide_reconciliation import transport_method

    if transport_method(request, asset) == "rigidrbf":
        from .guide_rigidrbf import evaluate as propose
        mesh, audit, points = propose(request, asset, cancel)
        contacts = ContactState(np.eye(4), points)
    else:
        asset, mesh, audit, contacts = legacy_update(request, asset, previous, cancel)
    return published_result(request, asset, previous, mesh, audit, contacts, cancel)


@dataclass(frozen=True)
class ContactState:
    frame: Any
    current: Any


def legacy_update(request, asset, previous, cancel):
    asset = guide_capture_upgrade.upgraded(request, asset, previous)
    if request.guide_update == "HARMONIC":
        from .harmonic_guide import HarmonicUpdate, captured

        asset = captured(request, asset)
        facade = HarmonicUpdate(request, asset, cancel)
        mesh, audit = facade.audited(resolved(request, asset, cancel, facade.gather()))
    else:
        mesh, audit, facade = kinetic_update(request, asset, cancel)
    return asset, mesh, audit, ContactState(facade.frame, facade.current)


def kinetic_update(request: Any, asset: Any, cancel: Any) -> tuple[Any, Any, Any]:
    """Predict by bone following, correct with the Kinetic Facade, audit validity and shape."""
    predicted = transported(request, asset, cancel)
    facade = guide_kinetic_facade.KineticFacade(request, asset, cancel)
    predicted = facade.predict(predicted)
    mesh, audit = guide_buried_sources.audited(request, facade.correct(predicted), asset)
    updated = guide_attachment_motion.apply(facade.inverse, mesh.array(0))
    captured, triangles = asset.arrays["vertices"], asset.arrays["triangles"]
    shape = guide_shape_quality.measured(captured, updated, triangles)
    return mesh, dict(audit, shape=shape), facade


def temporary_enclosure(request, asset):
    """Only the isolated fit with no tissue consumers may discard per-vertex bindings."""
    from .guide_material_transfer import fingerprint

    work = request.transport
    doc = request.document
    if not work or not work.fit_only or doc.objects or not request.checkpoint_stage:
        return False
    if request.guide_update != "KINETIC" or asset.digest != request.support_stage.attachment:
        return False
    if not doc.skin.reference or not all(row.enclosure for row in doc.guiding_surface.layers):
        return False
    reference = request.resources.skin[doc.skin.reference].arrays
    edits = reference.get("guide_edits")
    return "guide_origins" in reference and np.array_equal(edits, fingerprint([]))


def transported_arrays(request, asset, previous, mesh, cancel):
    from anthroforge.native.skin_gaps import binding_buffers

    arrays = dict(previous.arrays)
    if temporary_enclosure(request, asset):
        if cancel.is_set():
            raise ValueError("Guide transport cancelled.")
        for key in binding_buffers(0):
            arrays.pop(key, None)
        return arrays | skin_evaluation.binding_data({}, request.capture)
    bindings = request.scene.bind(mesh, request.cancel)
    return arrays | skin_evaluation.binding_data(bindings, request.capture)


def published_result(request: Any, asset: Any, previous: Any, mesh: Any,
                     audit: Any, contacts: ContactState, cancel: Any) -> ComputedStage:
    arrays = transported_arrays(request, asset, previous, mesh, cancel)
    metadata = json.loads(previous.metadata) | skin_evaluation.metadata(request.capture)
    metadata.update(
        guide_frame=skin_evaluation.root_frame(request.document), attachment_audit=audit,
        contact_frame=contacts.frame.tolist(), scp_minimum_thickness=request.minimum_thickness,
    )
    # Older readers pair this collider snapshot with the accepted guide and contact_frame.
    arrays["contact_latest"] = contacts.current
    stage = request.support_stage
    generation = stage.construction_generation or stage.attachment or stage.asset
    return ComputedStage(mesh, skin_assets.create(arrays, metadata), attachment=asset,
                         construction_generation=generation)


def evaluate(engine: Any, document: Any, resources: Any, cancel: Any, minimum: float,
             guide_update: str = "KINETIC", work: Any = None) -> Any:
    if document.guiding_surface.layers[0].prefix:
        from .guide_pose import transport_sequence
        return transport_sequence(engine, document, resources, cancel, minimum, guide_update, work)
    return single_guide(engine, document, resources, cancel, minimum, guide_update, work)


def single_guide(engine, document, resources, cancel, minimum, guide_update, work):
    asset = definition(document, resources)
    capture = guiding_surface.capture(engine, document, resources, cancel.handle)
    scene = skin_evaluation.prepare_scene(engine, capture.geometry, cancel.handle)
    try:
        request = DraftRequest(
            engine, document, resources, cancel.handle, capture, scene, True, minimum, guide_update,
            transport=work
        )
        return {"scp_guide": result(request, asset, cancel)}
    finally:
        scene.close()
