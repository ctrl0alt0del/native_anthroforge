"""Guided surfaces bind each boundary in its consumer placement and preserve the chosen side."""

from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core import guide_support
from anthroforge.core.entities import IDENTITY
from anthroforge.native import construction, guided_patches, guided_paths, tissue_inflation

from . import guide_correspondence, consumed_paths, curve_consumers, curve_sources, guide_landmarks, surface_operations
from .object_frames import Frames


def definition(session: Any, curves: Any, name: str, parent: str, owner: str, interior: Any) -> Any:
    if not curves:
        raise ValueError("Select the closed geodesic boundary of the surface.")
    layer = guide_support.identity(session.document.object(curves[0]))
    guide_support.require_boundaries(session.document, curves, layer)
    hit, = guide_landmarks.author_snap(session, [interior], layer)
    item = surface_operations.new_surface(session, curves[:1], "PATCH", name, parent, owner)
    uses = tuple(curve_consumers.bind(session, item, key) for key in curves)
    return replace(item, curves=uses, guide_interior=hit)


def trace(engine: Any, doc: Any, resources: Any, guide: Any, world: Any, use: Any, cancel: int) -> Any:
    asset = consumed_paths.accepted(doc, resources.paths, use.curve)
    if not asset.path.closed or asset.guide_asset != doc.guiding_surface.layer(guide_support.identity(doc.object(use.curve))).stage.asset:
        raise ValueError("Patch boundaries require current closed geodesics on the supporting guide layer.")
    if use.span not in (1, None):
        raise ValueError("An incomplete curve span cannot enclose a guided patch.")
    frame = construction.matrix(engine, world, curve_sources.use_frame(engine, doc, use))
    if np.allclose(frame, curve_sources.world(engine, doc, use.curve), rtol=0, atol=1e-14):
        path, faces = asset.path, asset.guide_faces
    else:
        path, faces = guided_paths.evaluate(guide, frame, asset.authored, cancel)
    transform = np.asarray(frame).reshape(4, 4)
    return path.array()[:, :3] @ transform[:3, :3].T + transform[:3, 3], faces


def evaluate(engine: Any, doc: Any, resources: Any, item: Any, cancel: int) -> Any:
    key, guide = guide_landmarks.mesh(doc, resources, item.guide_interior.layer)
    hit = guide_correspondence.resolve(doc.guiding_surface.layer(item.guide_interior.layer).stage, resources, item.guide_interior, cancel)
    faces = np.flatnonzero(np.all(np.sort(guide.array(3), axis=1) == sorted(hit.corners), axis=1))
    if len(faces) != 1:
        raise ValueError("The guide face chosen for the patch interior is ambiguous.")
    world = Frames(engine, doc).resolve(item)
    bounds = item.guide_boundaries or item.curves
    loops = [trace(engine, doc, resources, guide, world, use, cancel) for use in bounds]
    result = guided_patches.clip(guide, loops, int(faces[0]), hit.position, cancel)
    return tissue_inflation.source(result, construction.matrix(engine, world, IDENTITY, True), cancel)
