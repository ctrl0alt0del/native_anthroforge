"""Capture accepted construction inputs once at the coordinated base stage."""

from typing import Any

from anthroforge.core.construction import Curve
from anthroforge.core.surfaces import Surface
from anthroforge.core.points import Point
from anthroforge.core.tissue_base import TissueBaseState
from anthroforge.native import construction, tissue_inflation, topology

from .consumed_paths import accepted as accepted_path
from .object_frames import Frames
from .tissue_output import TissueOutput


def capture(engine: Any, document: Any, resources: Any, item: Any, cancel: int) -> TissueOutput:
    source, frames = document.object(item.source), Frames(engine, document)
    frame = construction.matrix(engine, frames.world(item.id), frames.world(source.id), True)
    if type(source) is Point and source.guide:
        from .guide_landmarks import point_frame

        frame = construction.matrix(engine, frames.world(item.id), point_frame(document, resources, source), True)
        return TissueOutput(base=TissueBaseState("POINT", frame, material_direction_version=1))
    if type(source) is Curve and source.engine == "GEODESIC":
        return curve_output(document, resources, source, frame)
    if type(source) is Surface and source.guide_interior:
        return surface_output(engine, document, resources, item, source, frame, cancel)
    raise ValueError("VCP requires guided construction.")


def curve_output(document: Any, resources: Any, curve: Curve, frame: Any) -> TissueOutput:
    asset = accepted_path(document, resources.paths, curve.id)
    from anthroforge.core.guide_support import identity
    if asset.guide_asset != document.guiding_surface.layer(identity(curve)).stage.asset:
        raise ValueError("Geodesic is waiting for the current SCP guide.")
    return TissueOutput(asset=curve.result.asset, base=TissueBaseState("CURVE", frame))


def require_result(result: Any) -> None:
    if not result.revision or result.status in ("failed", "invalid", "cancelled"):
        raise ValueError("Tissue construction has no usable accepted output.")


def surface_output(engine: Any, doc: Any, resources: Any, item: Any, source: Any, frame: Any, cancel: int) -> TissueOutput:
    from . import guided_tissue_charts

    if source.guide_boundaries:
        return guided_tissue_charts.capture(engine, doc, resources, item, source, frame, cancel)
    return membrane(resources, item, source, frame, cancel)


def membrane(resources: Any, item: Any, source: Any, frame: Any, cancel: int) -> TissueOutput:
    require_result(source.result)
    mesh = resources.meshes[source.result.asset].mesh
    if source.accepted_kind in ("LOFT", "BRANCHED"):
        mesh = tissue_inflation.refine(mesh, item.resolution, cancel)
    mesh = tissue_inflation.source(mesh, frame, cancel)
    previous = resources.meshes.get(item.base_result.asset)
    mesh = topology.finalize_surface(mesh, previous.mesh if previous else None, cancel)
    return TissueOutput(mesh=mesh, base=TissueBaseState("SURFACE", parts=source.accepted_parts))
