"""Schema-four tissue and binding records without runtime handles or class names."""

from typing import Any

from anthroforge.core.membrane_shape import Band, Morphology, NeutralProfile, Placement
from anthroforge.core.points import Anchor, Point
from anthroforge.core.results import EvaluationResult
from anthroforge.core.surface_references import SurfaceReference
from anthroforge.core.tissue_base import TissueBaseState
from anthroforge.core.tissue_constraints import TissueConstraint, TissueField
from anthroforge.core.tissue_diagnostics import TissueDiagnostic
from anthroforge.core.tissue_settings import (
    Correction,
    FieldPin,
    HeightSmoothing,
    SectionProfile,
    TissueCrop,
    TissueInflation,
    TissuePart,
    TissueRelaxation,
    TissueSide,
)
from anthroforge.core.tissues import TissueVCP

from .construction_codec import result_fields, tuples


def point(kind: str, state: dict[str, Any]) -> Point:
    from anthroforge.core.guide_landmarks import GuideLandmark

    if state.get("guide") is not None:
        state["guide"] = GuideLandmark(**tuples(state["guide"]))
    if kind == "guide_anchor":
        return Anchor(**state)
    return Point(**state)


def inflation(data: dict[str, Any]) -> TissueInflation:
    if "mode" not in data:
        raise ValueError("Missing tissue inflation strategy.")
    state = tuples(data)
    state["profile"] = SectionProfile(**tuples(state.get("profile", {})))
    return TissueInflation(**state)


def landmark(row, record):
    from anthroforge.core.guide_landmarks import GuideLandmark

    if record is FieldPin and set(row) != {"id", "hit", "spread_mm", "lift_percent"}:
        raise ValueError("Incomplete or unsupported constrained field pin.")
    return record(**(row | dict(hit=GuideLandmark(**tuples(row["hit"])))))


def side(data: dict[str, Any]) -> TissueSide:
    return TissueSide(
        inflation(data.get("inflation", {})),
        HeightSmoothing(**data.get("smoothing", {})),
        tuple(landmark(row, Correction) for row in data.get("corrections", ())),
        tuple(landmark(row, FieldPin) for row in data.get("pins", ())),
    )


def part(data: dict[str, Any]) -> TissuePart:
    state = dict(data, a=side(data.get("a", {})), b=side(data.get("b", {})))
    return TissuePart(**state)


def constraint(data: dict[str, Any]) -> TissueConstraint:
    state = tuples(data)
    reference = state.get("reference")
    state["reference"] = SurfaceReference(**reference) if reference else None
    return TissueConstraint(**state)


def shape_fields(state: dict[str, Any]) -> None:
    for key, record in (("placement", Placement), ("neutral", NeutralProfile)):
        if state.get(key) is not None:
            state[key] = record(**tuples(state[key]))
    shape = dict(state.get("morphology", {}))
    shape["bands"] = tuple(Band(**row) for row in shape.get("bands", ()))
    state["morphology"] = Morphology(**shape)


def tissue(state: dict[str, Any]) -> TissueVCP:
    completed_states(state)
    shape_fields(state)
    state["diagnostics"] = tuple(TissueDiagnostic(**row) for row in state.get("diagnostics", ()))
    state["base_state"] = TissueBaseState(**tuples(state.get("base_state", {})))
    state["parts"] = tuple(part(row) for row in state.get("parts", (dict(id="main"),)))
    state["relaxation"] = TissueRelaxation(**tuples(state.get("relaxation", {})))
    state["crop"] = TissueCrop(**tuples(state.get("crop", {})))
    state["fields"] = tuple(TissueField(**tuples(row)) for row in state.get("fields", ()))
    state["constraints"] = tuple(constraint(row) for row in state.get("constraints", ()))
    return TissueVCP(**state)


def completed_states(state: dict[str, Any]) -> None:
    from .tissue_material_codec import decode

    for name in ("base_result", "rest_result", "intrinsic_result", "final_result"):
        state[name] = EvaluationResult(**result_fields(state.get(name, {})))
    for name in ("rest_material", "intrinsic_material", "final_material"):
        state[name] = decode(state.get(name))
