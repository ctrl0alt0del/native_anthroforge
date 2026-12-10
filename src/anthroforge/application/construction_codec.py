"""Portable construction records. JSON arrays become immutable tuples at this boundary."""

from typing import Any

from anthroforge.core.construction import (
    Control,
    Curve,
    CurvePoint,
    Primitive,
)
from anthroforge.core.curve_engines import fields as curve_fields
from anthroforge.core.graph_construction import GraphConstruction, GraphRules
from anthroforge.core.graph_controls import ControlKey, KeyControl, MidControl
from anthroforge.core.hooks import ElementRef, HookBinding
from anthroforge.core.joints import Joint
from anthroforge.core.results import ControlResult, EvaluationResult, ReadRevision


def tuples(data: dict[str, Any]) -> dict[str, Any]:
    return {key: immutable(value) for key, value in data.items()}


def immutable(value: Any) -> Any:
    return tuple(immutable(item) for item in value) if isinstance(value, list) else value


def knot(data: dict[str, Any]) -> CurvePoint:
    from anthroforge.core.guide_landmarks import GuideLandmark

    values = tuples(data)
    if values.get("guide"):
        values["guide"] = GuideLandmark(**tuples(values["guide"]))
    return CurvePoint(**values)


def curve(data: dict[str, Any]) -> Curve:
    state = curve_fields(tuples(data))
    state["points"] = tuple(knot(p) for p in state["points"])
    state["result"] = EvaluationResult(**result_fields(state.get("result", {})))
    return Curve(**state)


IMPORTED = (
    "Imported mesh SCPs were removed in 0.5.2; prepare the mesh as a graph SCP with New SCP "
    "from mesh."
)


def primitive(data: dict[str, Any] | None) -> Primitive | None:
    """Projects saved before 0.5.2 may store other kinds; only graph SCPs load."""
    if data is None:
        return None
    kind = data.get("kind", "")
    if kind == "IMPORTED":
        raise ValueError(IMPORTED)
    if kind != "GRAPH":
        raise ValueError(f"{kind} SCPs were removed in 0.5.2; only graph SCPs load.")
    return Primitive(kind, source=data.get("source", ""))


REMOVED = "Deformers, lattice cages and thickness were removed in 0.5.2"


def refuse_removed(data: dict[str, Any], *keys: str) -> None:
    """Projects saved before 0.5.2 may carry SCP deformers, lattice cages or thickness; they
    have no equivalent on a graph SCP, so opening refuses them rather than dropping them."""
    if any(data.get(key) for key in keys):
        raise ValueError(f"{REMOVED}; {data.get('name', 'an object')} uses them.")
    for key in keys:
        data.pop(key, None)


def control(data: dict[str, Any]) -> Control:
    state = tuples(data)
    refuse_removed(state, "deformers", "points", "weights")
    if state.get("kind", "HOOK") != "HOOK":
        raise ValueError(f"{REMOVED}; {state.get('name', 'a control')} is a lattice.")
    for key in ("resolution", "interpolation", "outside"):
        state.pop(key, None)
    state["bindings"] = tuple(hook_binding(b) for b in state.get("bindings", ()))
    state["result"] = ControlResult(**result_fields(state.get("result", {})))
    return Control(**state)


def hook_binding(data: dict[str, Any]) -> HookBinding:
    state = tuples(data)
    state["element"] = ElementRef(**state["element"])
    return HookBinding(**state)


def entity_construction(data: dict[str, Any]) -> dict[str, Any]:
    data = tuples(data)
    data["primitive"] = primitive(data.get("primitive"))
    data["construction"] = graph_construction(data.get("construction"))
    data["joint"] = joint(data.get("joint"))
    refuse_removed(data, "deformers", "thickness")
    data["result"] = EvaluationResult(**result_fields(data.get("result", {})))
    return without_legacy_asset(data)


def graph_construction(data: dict[str, Any] | None) -> GraphConstruction | None:
    if data is None:
        return None
    state = tuples(data)
    rules = tuples(state["rules"])
    state["rules"] = GraphRules(**rules)
    state["controls"] = tuple((control_key(k), tuple(row)) for k, row in state["controls"])
    state["keys"] = tuple(control_key(k) for k in state["keys"])
    root = state.get("fk_root")
    state["fk_root"] = None if root is None else control_key(root)
    return GraphConstruction(**state)


def joint(data: dict[str, Any] | None) -> Joint | None:
    if data is None:
        return None
    return Joint(control_key(data["parent"]), control_key(data["child"]), bool(data["manual"]))


def control_key(data: dict[str, Any]) -> ControlKey:
    return KeyControl(**data) if "node" in data else MidControl(**data)


def without_legacy_asset(data: dict[str, Any]) -> dict[str, Any]:
    """Before 0.5.2 an SCP also stored its source asset as `asset`; the primitive holds it. A
    record with an asset and no primitive is an old imported mesh."""
    asset = data.pop("asset", "")
    if asset and data["primitive"] is None:
        raise ValueError(IMPORTED)
    return data


def result_fields(data: dict[str, Any]) -> dict[str, Any]:
    state = tuples(data)
    state["inputs"] = tuple(ReadRevision(**tuples(entry)) for entry in data.get("inputs", ()))
    return state
