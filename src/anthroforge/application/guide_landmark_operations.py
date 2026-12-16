"""Inspect and repair one identified guide witness with ordinary authoring history."""

from dataclasses import asdict, replace
from typing import Any

import numpy as np

from anthroforge.core.construction import Curve
from anthroforge.core.points import Point
from anthroforge.core.surfaces import Surface

from . import guide_correspondence, guide_landmarks, object_operations
from .object_frames import Frames


def witness(item: Any, landmark: str) -> Any:
    if isinstance(item, Point) and item.guide:
        return item.guide
    if hasattr(item, "loops") and landmark:
        return item.hits()[item.keys().index(landmark)]
    if isinstance(item, Surface) and item.guide_interior:
        return item.guide_interior
    if isinstance(item, Curve):
        for point in item.points:
            if landmark == point.id and point.guide:
                return point.guide
    raise ValueError("Choose a guided point, curve landmark or patch interior.")


def inspect(session: Any, target: str, landmark: str = "") -> dict[str, Any]:
    doc = session.document
    hit = witness(doc.object(target), landmark)
    stage = doc.guiding_surface.layer(hit.layer).stage
    result = dict(target=target, landmark=landmark, revision=stage.revision, authored=asdict(hit))
    try:
        guide_landmarks.mesh(doc, session.resources, hit.layer)
        current = guide_correspondence.resolve(stage, session.resources, hit)
        return result | dict(evaluated=asdict(current), reason="")
    except ValueError as error:
        return result | dict(evaluated=None, reason=str(error))


def repair(session: Any, target: str, revision: int, position: Any, landmark: str = "") -> None:
    doc = session.document
    original = witness(doc.object(target), landmark)
    if revision != doc.guiding_surface.layer(original.layer).stage.revision:
        raise ValueError("The supporting guide changed. Pick the repair location again.")
    item = object_operations.editable(session, target)
    witness(item, landmark)
    hit, = guide_landmarks.author_snap(session, [position], original.layer)
    updated = rebound(session, item, landmark, hit)
    object_operations.install(session, updated)


def rebound(session: Any, item: Any, landmark: str, hit: Any) -> Any:
    if hasattr(item, "loops"):
        hits = list(item.hits())
        hits[item.keys().index(landmark)] = hit
        return item.rebound(hits)
    if isinstance(item, Surface):
        return replace(item, guide_interior=hit)
    world = Frames(session.engine, session.document).world(item.id)
    inverse = np.linalg.inv(np.asarray(world).reshape(4, 4))
    local = tuple(session.engine.world_point(inverse, hit.position))
    if isinstance(item, Point):
        return replace(item, position=local, guide=hit)
    knots = tuple(replace(p, position=local, guide=hit) if p.id == landmark else p for p in item.points)
    return replace(item, points=knots)
