"""Materialize one immutable drawing domain per accepted top-level enclosure."""
import io
import json
from dataclasses import dataclass, replace
from uuid import uuid4

import numpy as np

from anthroforge.core.guiding_surface import GuideCheckpoint
from anthroforge.core.skin import SkinStage

from . import guide_attachment_capture, skin_assets, skin_avbd_capture, skin_evaluation
from .guide_tissue_constraints import overlaps


@dataclass(frozen=True)
class Snapshot:
    checkpoint: GuideCheckpoint
    mesh: object
    data: object
    attachment: object


def contents(asset, name):
    key = json.loads(asset.metadata)["files"][name]["array"]
    return asset.arrays[key]


def surface(engine, asset):
    xyz = np.frombuffer(contents(asset, "validated/latest.bin"), "<f8").reshape(-1, 3)
    faces = np.frombuffer(contents(asset, "validated/faces.bin"), "<i4")
    return engine.create_mesh(xyz, faces, np.arange(0, len(faces)+1, 3))


def prefix_result(request, bundle, rows, table):
    mesh = surface(request.engine, bundle.asset)
    sources = tuple(table[row["entity"]] for row in rows)
    capture = skin_avbd_capture.capture_rows(request.engine, sources, request.cancel)
    labels = np.load(io.BytesIO(contents(bundle.asset, "guide-contributors.npy")),
        allow_pickle=False)
    metadata = skin_evaluation.metadata(capture)
    metadata.update(construction=dict(enclosures=rows),
        guide_frame=skin_evaluation.root_frame(request.document))
    asset = skin_assets.create(dict(face_contributors=labels), metadata)
    definition = guide_attachment_capture.capture(replace(request, capture=capture), mesh, asset, migrated=True)
    return mesh, asset, definition


def fresh(bundle, state, first, triple, warnings):
    mesh, data, attachment = triple
    ancestry = np.load(io.BytesIO(contents(bundle.asset, "guide-origins.npy")), allow_pickle=False)
    info = json.loads(data.metadata)
    info.setdefault("audit", {})["peer_overlaps"] = warnings
    data = skin_assets.create(dict(data.arrays, vertex_origins=ancestry), info)
    identity = uuid4().hex
    stage = SkinStage(asset=str(uuid4()), data=data.digest, attachment=attachment.digest,
                      construction_generation=identity, revision=1)
    sources = tuple(r["entity"] for r in state["rows"])
    record = bundle.checkpoint
    step = GuideCheckpoint(identity, stage, record.source, state["construction"], record.prefix,
                           len(sources), sources, first=first, rigidrbf=True)
    return Snapshot(step, mesh, data, attachment)


def reusable(request):
    guide = request.document.guiding_surface
    result = {}
    for row in guide.layers:
        if row.enclosure and row.prefix and not row.transported:
            chain = result[row.prefix] = [row]
        elif not row.enclosure and row.stage.asset and result and row.predecessor == chain[-1].id:
            chain.append(row)
        else:
            break
    return result


def materialize(request, bundles, terminal=None):
    table = {skin_avbd_capture.identity(r.identity): r for r in request.capture.sources}
    return sequence(request, bundles, terminal, table, reusable(request))


def sequence(request, bundles, terminal, table, reuse):
    snapshots = []
    for i, bundle in enumerate(bundles):
        state = json.loads(bundle.asset.metadata).get("state", {})
        if "construction" not in state:
            return ()
        if bundle.reused and bundle.checkpoint.prefix in reuse:
            snapshots.extend(Snapshot(row, None, None, None)
                for row in reuse[bundle.checkpoint.prefix])
            continue
        final = terminal if i == len(bundles)-1 else None
        triple = final or prefix_result(request, bundle, state["rows"], table)
        warnings = overlaps(request, snapshots, state["rows"], table)
        snapshots.append(fresh(bundle, state, not i, triple, warnings))
    return tuple(snapshots)


def retain(session, sequence):
    from .assets import Asset

    for snap in sequence:
        if snap.mesh is None:
            continue
        session.assets[snap.checkpoint.stage.asset] = Asset(snap.mesh, "generated", "", 1., False)
        for asset in (snap.data, snap.attachment):
            session.resources.skin[asset.digest] = asset


def installed(sequence, reads, revision):
    rows = []
    transferring = any(s.mesh is not None and s.checkpoint.transported for s in sequence)
    for snapshot in sequence:
        row = snapshot.checkpoint
        if snapshot.mesh is not None:
            stage = replace(row.stage, inputs=reads, authored_revision=revision)
            row = replace(row, stage=stage, predecessor=rows[-1].id if rows else "")
        elif row.enclosure and not transferring:
            # Every reused prefix matched the current skeletal inputs by content.
            # Displacements in the chain have their own independent tissue reads.
            row = replace(row, stage=replace(row.stage, inputs=reads))
        rows.append(row)
    return tuple(rows)
