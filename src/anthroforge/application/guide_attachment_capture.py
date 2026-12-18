"""Capture one surface frame on the closest construction contributor of each guide vertex."""

from typing import Any

import numpy as np

from anthroforge.core.attachment_graph import OffsetTransport
from anthroforge.native import attachment_domains, point_attachments

from . import (
    guide_attachment_weights,
    guide_contact_surfaces,
    guide_correspondence,
    skin_assets,
)
from .skin_avbd_capture import identity


def structure(document: Any, *, chains=True) -> list[Any]:
    from .guiding_surface import skeletal_sources

    tree = [[e.id, e.parent] for e in document.entities]
    instances = sorted(identity(row) for row in skeletal_sources(document))
    from anthroforge.core import guide_passes, skin_avbd_settings

    guide = document.guiding_surface
    passes = guide_passes.signature(guide)
    config = skin_avbd_settings.decode(guide.draft_settings.configuration("AVBD"))
    passes += tuple((b.id, b.members, b.passes, b.groups) for b in config.batches if b.members)
    passes += tuple((b.id, b.chains) for b in config.batches if chains and b.chains)
    return [tree, instances, repr(passes)] if passes else [tree, instances]


def masks(mesh: Any, payload: Any) -> Any:
    if "face_contributors" not in payload.arrays:
        raise ValueError("Guide construction did not provide physical SCP contributors.")
    faces = mesh.array(3)
    contributors = payload.arrays["face_contributors"]
    if len(faces) != len(contributors):
        raise ValueError("Guide contributor rows do not match canonical faces.")
    result = np.zeros((mesh.counts[0], contributors.shape[1]), dtype=np.uint64)
    for corner in range(3):
        np.bitwise_or.at(result, faces[:, corner], contributors)
    if not np.all(np.any(result, axis=1)):
        raise ValueError("Guide vertex has no incident physical SCP contributor.")
    return result


def candidates(mask: Any, order: Any) -> list[str]:
    return sorted(key for i, key in enumerate(order) if int(mask[i // 64]) & (1 << (i % 64)))


def records(request: Any, mesh: Any, payload: Any, rows: Any) -> dict[str, Any]:
    captured = combined(list(source_batches(request, mesh, payload, rows)))
    distances = np.empty(len(captured["targets"]))
    for i, source in enumerate(rows.values()):
        selected = captured["targets"] == i
        distances[selected] = guide_attachment_weights.distances(
            source, captured["bindings"][selected], captured["references"][selected]
        )
    ordered = np.lexsort((captured["targets"], distances, captured["point_ids"]))
    _, first = np.unique(captured["point_ids"][ordered], return_index=True)
    return {k: v[ordered[first]] for k, v in captured.items()}


def source_batches(request: Any, mesh: Any, payload: Any, rows: Any) -> Any:
    order = guide_correspondence.sources(payload.metadata)
    if set(order) - rows.keys():
        raise ValueError("Guide contributor references a missing physical SCP.")
    contributors = masks(mesh, payload)
    for target, (key, source) in enumerate(rows.items()):
        if key not in order:
            continue
        bit = order.index(key)
        selected = np.flatnonzero(contributors[:, bit // 64] & np.uint64(1 << (bit % 64)))
        if len(selected):
            yield capture_source(request, mesh.array(0), selected, target, source)


def capture_source(request: Any, points: Any, selected: Any, target: int, source: Any) -> Any:
    _, values = point_attachments.capture(
        request.engine, [source.mesh.handle], [source.frame], points[selected],
        cancel=request.cancel,
    )
    return dict(point_ids=selected, targets=np.full(len(selected), target, np.int32),
                bindings=values, weights=np.ones(len(selected)), references=points[selected])


def combined(batches: Any) -> dict[str, Any]:
    if not batches:
        raise ValueError("Guide vertices have no contributing attachment surfaces.")
    arrays = {key: np.concatenate([batch[key] for batch in batches]) for key in batches[0]}
    order = np.lexsort((arrays["targets"], arrays["point_ids"]))
    return {key: value[order] for key, value in arrays.items()}


def source_definition(document: Any, row: Any) -> dict[str, Any]:
    entity = document.entity(row.identity.owner)
    domain = attachment_domains.identity(row.mesh, attachment_domains.producer(entity))
    xyz = guide_attachment_weights.world_vertices(row)[np.unique(row.mesh.array(3))]
    return dict(key=identity(row.identity), owner=entity.id, instance=row.identity.instance,
                domain=domain, frame=list(row.frame),
                bounds=[xyz.min(axis=0).tolist(), xyz.max(axis=0).tolist()])


def configuration(document: Any) -> Any:
    from .skin_builder_codec import encoded_record

    return encoded_record(document.guiding_surface.draft_settings.configuration())


def capture(request: Any, mesh: Any, payload: Any, *, migrated=False) -> Any:
    rows = dict(sorted((identity(row.identity), row) for row in request.capture.sources))
    names = ("vertices", "corners", "offsets", "triangles", "polygons")
    arrays = {name: mesh.array(i) for i, name in enumerate(names)}
    arrays.update(records(request, mesh, payload, rows))
    arrays.update(guide_contact_surfaces.Surfaces.capture(request).arrays())
    info = metadata(request, rows)
    if migrated:
        arrays["rigidrbf_contributors"] = payload.arrays["face_contributors"]
        info.update(rigidrbf=1, contributor_keys=guide_correspondence.sources(payload.metadata))
    asset = skin_assets.create(arrays, info)
    if not migrated and request.guide_update == "HARMONIC":
        from .harmonic_guide import captured
        return captured(request, asset)
    return asset


def metadata(request: Any, rows: Any) -> dict[str, Any]:
    return dict(
        schema=4,
        kind="guide_attachment_definition",
        motion="sum_displacements",
        capture_policy="closest_construction_contributor",
        offset_transport=OffsetTransport.SOURCE_AFFINE.name,
        structure=structure(request.document),
        sources=[source_definition(request.document, row) for row in rows.values()],
        minimum_thickness=request.minimum_thickness,
        configuration=configuration(request.document),
    )
