"""Upgrade retained guides at their last accepted pose, before the pending edit."""

import json
from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.native import attachment_domains, construction

from . import guide_attachment_capture, guide_attachment_motion, skin_avbd_capture
from .skin_avbd_capture import identity


def available(data: Any) -> bool:
    required = ("face_contributors", "source_vertices", "source_triangles")
    return all(k in data.arrays for k in required)


def restored_source(request: Any, row: Any, record: Any, points: Any, faces: Any) -> Any:
    frame = np.asarray(record["frame"]).reshape(4, 4)
    if np.linalg.det(frame[:3, :3]) < 0:
        faces = faces[:, ::-1]
    if len(points) != row.mesh.counts[0] or not np.array_equal(faces, row.mesh.array(3)):
        raise ValueError("Guide capture topology changed; recapture/rebuild required.")
    saved = request.resources.meshes.get(record["asset"])
    if saved is not None and np.array_equal(saved.mesh.array(3), faces):
        world = guide_attachment_motion.apply(frame, saved.mesh.array(0))
        if np.allclose(world, points, rtol=0, atol=1e-12):
            return replace(row, mesh=saved.mesh, frame=tuple(frame.flat))
    local = guide_attachment_motion.apply(np.linalg.inv(frame), points)
    mesh = construction.deformed(row.mesh, local, request.cancel)
    return replace(row, mesh=mesh, frame=tuple(frame.flat))


def original_rows(request: Any, data: Any, asset: Any) -> Any:
    live = {(r.identity.owner, r.identity.instance): r for r in request.capture.sources}
    domains = {r["key"]: r["domain"] for r in json.loads(asset.metadata)["sources"]}
    v, f = 0, 0
    for record in json.loads(data.metadata)["sources"]:
        row = live[record["owner"], record["instance"]]
        entity = request.document.entity(row.identity.owner)
        domain = attachment_domains.identity(row.mesh, attachment_domains.producer(entity))
        if domain != domains[identity(row.identity)]:
            raise ValueError(f"{entity.name}: attachment domain changed; rebuild required.")
        end_v, end_f = v + record["vertices"], f + record["triangles"]
        yield restored_source(request, row, record, data.arrays["source_vertices"][v:end_v],
                              data.arrays["source_triangles"][f:end_f] - v)
        v, f = end_v, end_f


def upgraded(request: Any, asset: Any, data: Any) -> Any:
    if json.loads(asset.metadata)["schema"] == 4:
        return asset
    if not available(data):
        raise ValueError("Guide capture lacks the previous geometry; rebuild required.")
    rows = tuple(original_rows(request, data, asset))
    previous = skin_avbd_capture.capture_rows(request.engine, rows, request.cancel)
    geometry = replace(previous.geometry, vertices=data.arrays["source_vertices"],
                       triangles=data.arrays["source_triangles"])
    mesh_id = request.document.guiding_surface.layers[0].stage.asset
    shell = request.resources.meshes[mesh_id].mesh
    minimum = json.loads(data.metadata).get("scp_minimum_thickness", request.minimum_thickness)
    capture = replace(previous, geometry=geometry)
    baseline = replace(request, capture=capture, minimum_thickness=minimum)
    return guide_attachment_capture.capture(baseline, shell, data)
