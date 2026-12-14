"""Reconcile session drafts only against accepted support and authored edits."""

from dataclasses import replace

import numpy as np

from anthroforge.core.tissues import TissueVCP

from .. import object_revisions
from .geometry import rows
from .ribbon import attach


def affected(before, after, draft):
    if not draft.membrane:
        return False
    for key in (draft.membrane, *draft.generated):
        old, new = before.registry.records.get(key), after.registry.records.get(key)
        if not old or not new or (old is not new and object_revisions.changed_ports(old, new)):
            return True
    return any(isinstance(o, TissueVCP) and o.source == draft.membrane for o in after.objects)


def transform(points, rotation, offset):
    return rows(np.asarray(points) @ rotation + offset) if points else ()


def moved_region(mesh, rotation, offset):
    points = mesh.array(0) @ rotation + offset
    return mesh.engine.create_mesh(points, mesh.array(1), mesh.array(2))


def moved(stroke, rotation, offset):
    return replace(stroke, points=transform(stroke.points, rotation, offset),
                   normals=transform(stroke.normals, rotation, 0),
                   flow=transform(stroke.flow, rotation, offset),
                   stations=transform(stroke.stations, rotation, offset),
                   regions=tuple(moved_region(m, rotation, offset) for m in stroke.regions))


def rigid(source, target):
    x, y = source.mean(0), target.mean(0)
    u, _, vt = np.linalg.svd((source - x).T @ (target - y))
    u[:, -1] *= np.sign(np.linalg.det(u @ vt))
    rotation = u @ vt
    offset = y - x @ rotation
    if np.allclose(source @ rotation + offset, target, atol=1e-7, rtol=1e-8):
        return rotation, offset
    return None


def transport(draft, old, new, asset):
    if not draft.support:
        return replace(draft, asset=asset)
    if old is None or not set(draft.support).issubset(map(tuple, new.array(3))):
        return None
    ids = np.unique(draft.support)
    motion = rigid(old.array(0)[ids], new.array(0)[ids])
    if motion is None:
        return None
    strokes = tuple(moved(s, *motion) for s in draft.strokes)
    positions = transform([f["position"] for f in draft.findings], *motion)
    findings = tuple(dict(f, position=p) for f, p in zip(draft.findings, positions, strict=True))
    moved_draft = replace(draft, asset=asset, strokes=strokes, findings=findings, ribbon=None)
    return attach(new, moved_draft) if draft.ribbon else moved_draft


def retained(session, before, draft):
    doc = session.document
    row = next((row for row in doc.guiding_surface.layers if row.id == draft.layer), None)
    if not row or affected(before, doc, draft):
        return None
    asset = row.stage.asset
    if not asset or asset == draft.asset or asset not in session.assets:
        return draft
    old = session.assets.get(draft.asset)
    return transport(draft, old.mesh if old else None, session.assets[asset].mesh, asset)
