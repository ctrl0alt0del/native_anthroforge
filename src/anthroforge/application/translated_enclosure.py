"""Transport an accepted skeletal enclosure when every physical input translates together."""

import json
from typing import Any

import numpy as np

from anthroforge.core.results import Port
from anthroforge.core.skin_avbd_settings import decode
from anthroforge.native import construction

from . import guiding_surface
from .skin_draft_build import DraftOutput


def eligible(request: Any) -> bool:
    from .skin_builder_registry import BUILDERS

    guide = request.document.guiding_surface
    if getattr(request, "target", "") or guide.layers[0].prefix:
        return False
    if not request.skeletal or not guide.applied_draft or not guide.layers[0].stage.asset:
        return False
    config = guide.draft_settings.configuration()
    if guide.applied_draft.builder_version != BUILDERS[config.builder].version:
        return False
    if config != guide.applied_draft.configuration or json.loads(decode(config).plan):
        return False
    port = Port(str(request.document.id), "guide_scp_inputs")
    return guiding_surface.signature(request.document, port) in guide.layers[0].stage.inputs


def displacement(old: Any, geometry: Any) -> Any:
    for key in ("triangles", "owners", "segments", "segment_owners"):
        if not np.array_equal(old["source_" + key], getattr(geometry, key)):
            return None
    before, after = old["source_vertices"], geometry.vertices
    if before.shape != after.shape or not len(before):
        return None
    shift = after[0] - before[0]
    tolerance = 16 * np.finfo(float).eps * max(1., np.abs(after).max(), np.abs(before).max())
    if np.linalg.norm(shift) <= tolerance or np.max(np.abs((after - before) - shift)) > tolerance:
        return None
    return shift


def reuse(request: Any) -> DraftOutput | None:
    if not eligible(request):
        return None
    stage = request.document.guiding_surface.layers[0].stage
    data = request.resources.skin.get(stage.data)
    if not data or "face_contributors" not in data.arrays:
        return None
    info = json.loads(data.metadata)
    if info.get("scp_minimum_thickness") != request.minimum_thickness:
        return None
    shift = displacement(data.arrays, request.capture.geometry)
    if shift is None:
        return None
    return translated(request, stage, data, info, shift)


def translated(request, stage, data, info, shift):
    mesh = request.resources.meshes[stage.asset].mesh
    shifted = construction.deformed(mesh, mesh.array(0) + shift, request.cancel)
    details = {k: info[k] for k in ("quality", "construction")}
    return DraftOutput(shifted, details, material={"face_contributors": data.arrays["face_contributors"]})
