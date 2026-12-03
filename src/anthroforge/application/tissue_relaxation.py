"""Native relaxation captures explicit accepted sources and anatomical providers."""

from typing import Any

from anthroforge.core.entities import IDENTITY
from anthroforge.native import construction
from anthroforge.native import tissue_relaxation as native

from . import guide_landmarks, tissue_region_goals
from .object_frames import Frames
from .tissue_output import TissueOutput


def source(engine: Any, document: Any, resources: Any, item: Any) -> native.Source:
    value, base = native.Source(), item.base_state
    value.frame[:] = base.frame
    if base.kind == "SURFACE":
        value.mesh = resources.meshes[item.base_result.asset].mesh.handle
    elif base.kind == "CURVE":
        value.path = resources.paths[item.base_result.asset].path.handle
    elif base.kind == "POINT" and item.relaxation.mode == "GEOMETRIC":
        host(engine, document, resources, item, value)
    return value


def host(engine: Any, document: Any, resources: Any, item: Any, value: native.Source) -> None:
    from anthroforge.core.guide_support import support
    _, surface = guide_landmarks.mesh(document, resources, support(document, item))
    value.host = surface.handle
    frame = Frames(engine, document).world(item.id)
    value.host_frame[:] = construction.matrix(engine, frame, IDENTITY, True)


def evaluate(engine: Any, document: Any, resources: Any, item: Any, cancel: int) -> TissueOutput:
    mesh = resources.meshes[item.rest_result.asset].mesh
    goals = tissue_region_goals.resolve(engine, document, resources, item, cancel)
    result, diagnostic = native.evaluate(
        mesh, source(engine, document, resources, item), item, cancel, goals
    )
    return TissueOutput(mesh=result, diagnostics=(diagnostic,))
