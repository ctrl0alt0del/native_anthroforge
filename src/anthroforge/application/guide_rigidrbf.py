"""Bridge owned skeletal snapshots to one joint solve and an independent endpoint audit."""

import json
from dataclasses import dataclass
from functools import partial
from threading import Lock

import numpy as np

from anthroforge.native import attachment_domains, topology
from anthroforge.native.rigidrbf import Mesh, RigidRBF

from . import guide_attachment_audit, guide_shape_quality
from .guide_contact_surfaces import Surfaces
from .skin_avbd_capture import identity


class Bindings:
    """Only idle plans are cached. A worker removes its plan until publication is possible."""

    def __init__(self, limit=256 * 1024**2):
        self.lock = Lock()
        self.limit = limit
        self.entries = {}

    def take(self, key):
        with self.lock:
            return self.entries.pop(key, (0, None))[1]

    def release(self, key, model):
        size = model.size()
        if size > self.limit:
            return
        with self.lock:
            self.entries.pop(key, None)
            while self.entries and size + sum(n for n, _ in self.entries.values()) > self.limit:
                self.entries.pop(next(iter(self.entries)))
            self.entries[key] = size, model


@dataclass(frozen=True)
class Pose:
    drivers: dict
    changed: set
    moved: tuple
    obstacles: tuple


def indexed(surfaces):
    return tuple(Mesh(surfaces.points[sl], faces) for sl, faces in surfaces.slices())


def pose(reference, current, keys):
    reference.require_domain(current)
    meshes = indexed(current)
    changed, moved = set(), []
    if len(meshes) != 2 * len(keys):
        raise ValueError("Incomplete skeletal obstacle pairs.")
    for i, key in enumerate(keys):
        start, stop = reference.ranges[[2 * i, 2 * i + 2], 0]
        if np.abs(current.points[start:stop] - reference.points[start:stop]).max() > 1e-12:
            changed.add(key)
            moved.extend(meshes[2 * i:2 * i + 2])
    return Pose(dict(zip(keys, meshes[::2], strict=True)), changed, tuple(moved), meshes)


def regions(faces, labels, contributors, count):
    if len(faces) != len(labels) or len(contributors) > 64 * labels.shape[1]:
        raise ValueError("Invalid RigidRBF contributor layout.")
    results = {}
    for i, key in enumerate(contributors):
        found = labels[:, i // 64] & np.uint64(1 << (i % 64))
        if found.any():
            mask = np.zeros(count, dtype=bool)
            mask[faces[found != 0].ravel()] = True
            results[key] = mask
    return results


def bind(asset, keys, reference, cancel):
    arrays = asset.arrays
    target = Mesh(arrays["vertices"], arrays["triangles"])
    contributors = json.loads(asset.metadata)["contributor_keys"]
    masks = regions(target.faces, arrays["rigidrbf_contributors"], contributors, len(target.points))
    raw = dict(zip(keys, indexed(reference)[::2], strict=True))
    return RigidRBF(target, raw, regions=masks, cancel=cancel)


def source_keys(request, asset):
    records = json.loads(asset.metadata)["sources"]
    current = {identity(row.identity): row for row in request.capture.sources}
    keys = tuple(row["key"] for row in records)
    if tuple(sorted(current)) != keys:
        raise ValueError("Full rebuild required. Skeletal source identities changed.")
    for record in records:
        entity = request.document.entity(record["owner"])
        row = current[record["key"]]
        domain = attachment_domains.identity(row.mesh, attachment_domains.producer(entity))
        if domain != record["domain"]:
            raise ValueError(f"Full rebuild required. {entity.name} attachment domain changed.")
    return keys


def cancelled(cancel):
    if cancel.is_set():
        raise ValueError("RigidRBF guide update cancelled.")


def solve(model, inputs, audit, cancel):
    proposal = model.propose(inputs.drivers, inputs.changed, inputs.moved, cancel)
    for iteration in range(33):
        cancel()
        try:
            mesh, report = audit(proposal.points)
            report.update(method="RigidRBF", lifts=iteration, active=int(proposal.active.sum()))
            return mesh, report
        except guide_attachment_audit.ContainmentError as error:
            if iteration == 32 or not error.correctable:
                raise
            proposal = model.correct(proposal, inputs.obstacles[error.side::2])
    raise ValueError("RigidRBF correction limit exceeded.")


def audit_mesh(request, arrays, points):
    args = [points, *(arrays[k] for k in ("corners", "offsets", "triangles", "polygons"))]
    mesh = topology.restore(request.engine, args)
    report = guide_attachment_audit.run(request, mesh)
    report["shape"] = guide_shape_quality.measured(arrays["vertices"], points, arrays["triangles"])
    return mesh, report


def evaluate(request, asset, cancel):
    keys = source_keys(request, asset)
    reference = Surfaces.retained(asset.arrays)
    current = Surfaces.capture(request)
    inputs = pose(reference, current, keys)
    cache = request.transport.bindings if request.transport else None
    model = cache.take(asset.digest) if cache else None
    check = partial(cancelled, cancel)
    check()
    model = model or bind(asset, keys, reference, check)
    mesh, receipt = solve(model, inputs, partial(audit_mesh, request, asset.arrays), check)
    receipt["unweighted_sources"] = model.unsupported
    if cache:
        cache.release(asset.digest, model)
    return mesh, receipt, current.points
