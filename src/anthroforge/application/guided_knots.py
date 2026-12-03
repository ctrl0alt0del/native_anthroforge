"""Bind edited curve landmarks once, and recover them independently for evaluation."""

from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core import guide_support
from anthroforge.core.construction import Curve
from anthroforge.core.tissues import TissueVCP

from . import guide_correspondence, guide_landmarks
from .object_frames import Frames


def leaving(session: Any, before: Any, item: Any) -> Any:
    if getattr(before, "engine", "") != "GEODESIC":
        return item
    consumers = session.document.registry.consumers.get(item.id, ())
    names = [obj.name for key in consumers if isinstance(obj := session.document.object(key), TissueVCP)
             or getattr(obj, "guide_interior", None)]
    if names:
        raise ValueError("GEODESIC is required by " + ", ".join(sorted(names)))
    return replace(item, points=tuple(replace(p, guide=None) for p in item.points))


def bind(session: Any, before: Any, item: Any, layer: str = "") -> Any:
    if not isinstance(item, Curve):
        return item
    if item.engine != "GEODESIC":
        return leaving(session, before, item)
    previous = {p.id: p for p in getattr(before, "points", ())}
    moved = before and (before.matrix, before.parent) != (item.matrix, item.parent)
    knots = [p for p in item.points if moved or not p.guide or p.position != previous.get(p.id, p).position]
    return bind_knots(session, item, knots, layer) if knots else item


def bind_knots(session: Any, item: Any, knots: Any, layer: str = "") -> Any:
    frame = Frames(session.engine, session.document).resolve(item)
    requested = [session.engine.world_point(frame, p.position) for p in knots]
    layer = guide_support.identity(item, layer or session.document.guiding_surface.active)
    hits = guide_landmarks.author_snap(session, requested, layer)
    inverse = np.linalg.inv(np.asarray(frame).reshape(4, 4))
    edits = {p.id: placed(p, hit, inverse) for p, hit in zip(knots, hits, strict=True)}
    return replace(item, points=tuple(edits.get(p.id, p) for p in item.points))


def placed(knot: Any, hit: Any, inverse: Any) -> Any:
    xyz = inverse[:3, :3] @ hit.position + inverse[:3, 3]
    return replace(knot, position=tuple(xyz.tolist()), guide=hit)


def evaluated(document: Any, resources: Any, curve: Any, frame: Any, cancel: int) -> Any:
    transform = np.asarray(frame).reshape(4, 4)
    inverse = np.linalg.inv(transform)
    knots = []
    for knot in curve.points:
        hit = knot.guide
        requested = transform[:3, :3] @ knot.position + transform[:3, 3]
        if hit and np.allclose(requested, hit.position, rtol=0, atol=1e-10):
            hit = guide_correspondence.resolve(document.guiding_surface.layer(hit.layer).stage, resources, hit, cancel)
            knot = placed(knot, hit, inverse)
        knots.append(knot)
    return replace(curve, points=tuple(knots))
