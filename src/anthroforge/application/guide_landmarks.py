"""Snap authored locations and retain the chosen triangle on the current skeletal guide."""

from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core import guide_support
from anthroforge.core.entities import IDENTITY
from anthroforge.core.guide_landmarks import GuideLandmark
from anthroforge.core.results import Port
from anthroforge.core.tissues import TissueVCP
from anthroforge.native import point_attachments

from . import guide_correspondence, skin_builder_configuration
from .object_frames import Frames


def mesh(document: Any, resources: Any, layer: str = "") -> tuple[str, Any]:
    projected = skin_builder_configuration.projected(document, skin_builder_configuration.automatic(document.guiding_surface))
    from . import guide_layers
    layer = layer or document.guiding_surface.active
    if not guide_layers.current(projected, resources, layer):
        raise ValueError(f"A current guiding surface is required for layer {layer}.")
    key = projected.guiding_surface.layer(layer).stage.asset
    return key, resources.meshes[key].mesh


def snap(document: Any, resources: Any, positions: Any, cancel: int = 0, layer: str = "") -> tuple[GuideLandmark, ...]:
    layer = layer or document.guiding_surface.active
    key, surface = mesh(document, resources, layer)
    _, records = point_attachments.capture(surface.engine, [surface.handle], [IDENTITY], positions, cancel=cancel)
    data = resources.skin.get(document.guiding_surface.layer(layer).stage.data)
    return tuple(guide_correspondence.identified(key, surface, data, row[:3], row[3:6], layer) for row in records)


def author_snap(session: Any, positions: Any, layer: str) -> tuple[GuideLandmark, ...]:
    from . import guide_layers

    guide_layers.require_hit(session, layer)
    return snap(session.document, session.resources, positions, layer=layer)


def placed_point(session: Any, item: Any, position: Any, layer: str = "") -> Any:
    frame = Frames(session.engine, session.document).resolve(item)
    world = session.engine.world_point(frame, position)
    hit, = author_snap(session, [world], layer=guide_support.identity(item, layer or session.document.guiding_surface.active))
    inverse = np.linalg.inv(np.asarray(frame).reshape(4, 4))
    local = session.engine.world_point(inverse, hit.position)
    return replace(item, position=tuple(local), guide=hit)


def point_frame(document: Any, resources: Any, item: Any) -> Any:
    _, surface = mesh(document, resources, item.guide.layer)
    stage = document.guiding_surface.layer(item.guide.layer).stage
    hit, reference = guide_correspondence.material_match(stage, resources, item.guide)
    record = np.zeros((1, 28))
    record[0, :3] = hit.corners
    record[0, 3:6] = hit.weights
    frame = point_attachments.resolve(surface.engine, [surface.handle], [IDENTITY], [0], record)[0]
    if reference is not None:
        transport_material_direction(frame.reshape(4, 4), reference)
    return frame


def transport_material_direction(frame: Any, reference: Any) -> None:
    """Rotate the authored tangent by the shortest rotation between the two normals."""
    before, _ = guide_correspondence.support(reference)
    after = frame[:3, 2]
    tangent = reference[1] - reference[0]
    # Landmark recovery admits only faces within 60 degrees of the reference normal.
    tangent -= (tangent @ after) / (1 + before @ after) * (before + after)
    frame[:3, 0] = tangent / np.linalg.norm(tangent)
    frame[:3, 1] = np.cross(after, frame[:3, 0])


def refresh_legacy_point_bases(session: Any) -> None:
    from . import tissue_tasks
    from .construction_policy import mode

    doc = session.document
    seeds = set()
    for vcp in doc.registry.anatomy.values():
        if not isinstance(vcp, TissueVCP) or vcp.base_state.kind != "POINT":
            continue
        hit = getattr(doc.registry.records.get(vcp.source), "guide", None)
        if hit and not vcp.base_state.material_direction_version and mode(doc, vcp.id) != "MANUAL":
            if hit.asset != doc.guiding_surface.layer(hit.layer).stage.asset:
                seeds.add(Port(vcp.id, "base"))
    if seeds:
        tissue_tasks.edited(session, seeds, released=True)
