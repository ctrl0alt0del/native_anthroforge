"""Explicit construction record variants; no native handles or Python class names in files."""

from dataclasses import asdict
from typing import Any

from anthroforge.core.construction import Curve
from anthroforge.core.curve_engines import fields as curve_fields
from anthroforge.core.curve_uses import CurveUse
from anthroforge.core.entities import attachment_from
from anthroforge.core.fiber_support_policy import FiberSupportPolicy
from anthroforge.core.fibers import AttachedCurve, Fiber, FiberBinding, FiberEdit
from anthroforge.core.guide_landmarks import GuideLandmark
from anthroforge.core.membranes import Arrow, BoundaryPoint, DirectMembrane, Membrane, Route
from anthroforge.core.mirroring import SymmetricHalf
from anthroforge.core.object_registry import Authored
from anthroforge.core.points import Anchor, Point
from anthroforge.core.reference_images import ImageCalibration, ReferenceImage
from anthroforge.core.results import EvaluationResult
from anthroforge.core.surface_branches import SurfaceBranch
from anthroforge.core.surface_references import SurfaceReference
from anthroforge.core.surfaces import Surface, SurfaceAlignment
from anthroforge.core.tissues import TissueVCP

from . import surface_reference_codec, tissue_codec, vcp_format
from .construction_codec import knot, result_fields, tuples

KINDS = {
    Curve: "curve",
    AttachedCurve: "attached_curve",
    Fiber: "guide_fiber",
    Surface: "surface",
    ReferenceImage: "reference_image",
    Point: "point",
    Anchor: "guide_anchor",
    Membrane: "guide_membrane",
    DirectMembrane: "direct_membrane_1",
    TissueVCP: vcp_format.GUIDED,
}


def encode(item: Authored) -> dict[str, Any]:
    state = asdict(item)
    kind = vcp_format.tissue_kind(state) if isinstance(item, TissueVCP) else KINDS[type(item)]
    return {"kind": kind, "state": state}


def decode(data: dict[str, Any]) -> Authored:
    vcp_format.require_kind(data, "construction record")
    kind, state = str(data["kind"]), tuples(data["state"])
    state["result"] = EvaluationResult(**result_fields(state.get("result", {})))
    if kind in ("curve", "attached_curve", "guide_fiber"):
        return decode_curve(kind, state)
    if kind in ("surface", "guide_membrane", "direct_membrane_1"):
        return decode_surface(kind, state)
    if kind in ("point", "guide_anchor"):
        return tissue_codec.point(kind, state)
    if kind in vcp_format.SUPPORTED:
        return tissue_codec.tissue(state)
    if kind == "reference_image":
        return decode_image(state)
    raise ValueError(f"Unsupported construction object kind: {kind}")


def decode_surface(kind: str, state: dict[str, Any]) -> Surface:
    from anthroforge.core.guide_landmarks import GuideLandmark

    if state.get("guide_interior"):
        state["guide_interior"] = GuideLandmark(**tuples(state["guide_interior"]))
    state["mirror_plane"] = SymmetricHalf(**state.get("mirror_plane", {}))
    state["curves"] = tuple(CurveUse(**tuples(use)) for use in state["curves"])
    state["guide_boundaries"] = tuple(CurveUse(**tuples(use)) for use in state.get("guide_boundaries", ()))
    state["alignment"] = tuple(
        SurfaceAlignment(**tuples(row)) for row in state.get("alignment", ())
    )
    state["branches"] = tuple(SurfaceBranch(**tuples(row)) for row in state.get("branches", ()))
    if kind == "direct_membrane_1":
        return decode_membrane(state)
    return (Membrane if kind == "guide_membrane" else Surface)(**state)


def decode_membrane(state):
    from .membrane_attachments import decode
    state["attachments"] = decode(state.get("attachments"))

    def point(value):
        return BoundaryPoint(**(value | dict(hit=GuideLandmark(**tuples(value["hit"])))))

    def arrow(value):
        return Arrow(**(tuples(value) | dict(hits=tuple(GuideLandmark(**tuples(hit)) for hit in value["hits"]))))

    state["loops"] = tuple(tuple(point(p) for p in row) for row in state["loops"])
    state["routes"] = tuple(Route(**tuples(route)) for route in state["routes"])
    state["arrows"] = tuple(arrow(a) for a in state["arrows"])
    state["face_selection"] = tuple(state.get("face_selection", ()))
    return DirectMembrane(**state)


def decode_image(state: dict[str, Any]) -> ReferenceImage:
    calibration = state.get("calibration")
    state["calibration"] = ImageCalibration(**tuples(calibration)) if calibration else None
    return ReferenceImage(**state)


def decode_curve(kind: str, state: dict[str, Any]) -> Curve:
    state = curve_fields(state)
    state["symmetric"] = SymmetricHalf(**state["symmetric"]) if state.get("symmetric") else None
    state["points"] = tuple(knot(point) for point in state["points"])
    if kind == "guide_fiber":
        return Fiber(**state)
    if kind == "attached_curve":
        state["bindings"] = tuple(decode_binding(binding) for binding in state["bindings"])
        state["edit"] = decode_edit(state.get("edit"))
        state["supports"] = tuple(surface_reference_codec.capture(row) for row in state["supports"])
        state["support_policy"] = decode_support_policy(state.get("support_policy", {}))
        return AttachedCurve(**state)
    return Curve(**state)


def decode_support_policy(data: dict[str, Any]) -> FiberSupportPolicy:
    if set(data) - {"automatic", "included", "excluded"}:
        raise ValueError("Unknown deformation support policy setting.")
    fields = {
        key: tuple(SurfaceReference(**ref) for ref in data.get(key, ()))
        for key in ("included", "excluded")
    }
    return FiberSupportPolicy(automatic=data.get("automatic", True), **fields)


def decode_binding(data: dict[str, Any]) -> FiberBinding:
    state = dict(data)
    value = state.get("attachment")
    state["attachment"] = attachment_from(value) if value else None
    if state.get("guide"):
        state["guide"] = GuideLandmark(**tuples(state["guide"]))
    return FiberBinding(**state)


def decode_edit(data: Any) -> FiberEdit | None:
    if not data:
        return None
    state = tuples(data)
    state["candidates"] = tuple(SurfaceReference(**row) for row in state["candidates"])
    return FiberEdit(**state)
