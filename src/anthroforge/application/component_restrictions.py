"""Component-specific restrictions project the existing formula and junction policies."""

from typing import Any

from anthroforge.core.numeric_properties import PropertyRef, overlaps


def curve_reason(session: Any, curve: Any, point: Any, part: str) -> str:
    if curve.engine == "PARAMETRIC":
        return "Generated positions are formula-controlled."
    if part == "position" and point.junction:
        junction = next(j for j in session.document.junctions if j.id == point.junction)
        if session.document.object(junction.source.curve).engine == "PARAMETRIC":
            return "This junction follows a Parametric source; edit its variables."
    return ""


def weights(ref: Any, reason: str, writers: Any = ()) -> dict[str, Any]:
    """Only tissue field points carry a component weight since deformers left in 0.5.2."""
    if ref["part"] != "field":
        return dict(weight_editable=False, weight_reason="This component has no weight.")
    reason = reason or driven_reason(writers, weight_property(ref))
    return dict(weight_editable=not reason, weight_reason=reason, weight=ref["weight"])


def weight_property(ref: Any) -> Any:
    return PropertyRef(ref["owner"], ("fields", "@" + ref["field"], "values"), ref["index"])


def position_property(ref: Any) -> Any:
    part = ref["part"]
    if ref.get("curve"):
        return PropertyRef(ref["curve"], ("points", "@" + ref["point"], part))
    if part == "control":
        return PropertyRef(ref["owner"], ("transform", "position"))
    if part == "tissue_control":
        path = ("parts", "@" + ref["piece"], ref["side"], "inflation", "control")
        return PropertyRef(ref["owner"], path)
    return None


def driven_reason(writers: Any, reference: Any) -> str:
    if reference is not None:
        for target, identity in writers:
            if overlaps(target, reference):
                return f"This component is driven by formula {identity}; disable it to edit."
    return ""


def reference(group: Any, index: int, writers: Any) -> Any:
    row = group.reference(index)
    reason = row.get("reason", "") or driven_reason(writers, position_property(row))
    return dict(row, readonly=bool(reason), reason=reason)


def writers(document: Any) -> Any:
    return tuple(
        (f.target, f.id) for d in document.driving_shortcuts for f in d.formulas if f.enabled
    )
