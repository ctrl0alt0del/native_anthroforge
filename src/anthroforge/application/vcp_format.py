"""Verify active and retained VCP schemas before allocating resources or adopting a project."""

from typing import Any

from anthroforge.core import inflation_modes as modes

GUIDED = "layered_vcp_3"
PINNED = "layered_vcp_4"
PLACED = "layered_vcp_5"
SUPPORTED = frozenset((GUIDED, PINNED, PLACED))
MATERIALS = ("rest_material", "intrinsic_material", "final_material")
LEGACY = frozenset(
    ("tissue", "mesh_vcp", "guided_vcp_1", "layered_vcp_1", "fiber", "anchor", "membrane")
)


def tissue_kind(state):
    from dataclasses import asdict

    from anthroforge.core.membrane_shape import Morphology

    for value in (state, *(state.get(name) for name in MATERIALS)):
        if value and (value.get("placement") or value.get("neutral")
                      or value.get("morphology", asdict(Morphology())) != asdict(Morphology())):
            return PLACED
    # Older readers ignore unfamiliar side fields. Use a kind they explicitly reject.
    for value in (state, *(state.get(name) for name in MATERIALS)):
        if value and any(p[key].get("pins") for p in value["parts"] for key in ("a", "b")):
            return PINNED
    return GUIDED


def require(scene: dict[str, Any], scope: str = "main") -> None:
    records = scene.get("objects", ())
    for record in records:
        require_kind(record, scope)
    reconstruction = scene.get("reconstruction") or {}
    for row in reconstruction.get("snapshots", ()):
        require(row["scene"], f"{scope}/snapshot/{row['id']}")
    sources = index_sources(records, scope)
    for row in records:
        if row["kind"] in SUPPORTED:
            require_tissue(row.get("state", {}), sources, scope)


def index_sources(records, scope):
    result = {}
    for row in records:
        key = row.get("state", {}).get("id")
        if key is None:
            continue
        if not isinstance(key, str) or key in result:
            raise ValueError(f"Invalid or duplicate construction identity in {scope}: {key!r}.")
        result[key] = row
    return result


def require_kind(record: dict[str, Any], scope: str) -> None:
    kind = str(record.get("kind"))
    if kind in LEGACY or ("vcp" in kind.lower() and kind not in SUPPORTED):
        state = record.get("state", {})
        name = state.get("name", "VCP")
        raise ValueError(f"Unsupported VCP format in {scope}: {name} ({state.get('id', '')}).")


def source_modes(source, records, where):
    kind = source.get("kind")
    if kind == "direct_membrane_1":
        return "Direct Membrane", frozenset(modes.DIRECT)
    if kind == "guide_anchor":
        return "Anchor", modes.POINT
    if kind == "guide_fiber":
        return "Fiber", modes.CURVE
    if kind == "guide_membrane":
        state = source["state"]
        curves = (records.get(use["curve"], {}) for use in state.get("curves", ()))
        closed = state.get("close_across") or any(c.get("state", {}).get("closed") for c in curves)
        return "Membrane", modes.surface(state.get("kind", "LOFT"), closed)
    raise ValueError(f"{where} has a missing or unsupported construction source.")


def require_tissue(state, records, scope):
    where = f"VCP in {scope}, {state.get('name', 'Tissue')} ({state.get('id', '')})"
    source, allowed = source_modes(records.get(state.get("source"), {}), records, where)
    require_parts(state, allowed, f"{where}, {source}, authored")
    for name in MATERIALS:
        if state.get(name) is not None:
            require_parts(state[name], allowed, f"{where}, {source}, {name}")


def require_parts(state, allowed, location):
    parts = state.get("parts") if isinstance(state, dict) else None
    if not isinstance(parts, (list, tuple)) or not parts:
        raise ValueError(f"{location} is missing its inflation parts.")
    if state.get("both_sides"):
        allowed = allowed & modes.TWO_SIDED
    for part in parts:
        if not isinstance(part, dict):
            raise ValueError(f"{location} has an invalid inflation part.")
        for key in ("a", "b"):
            where = f"{location}, part {part.get('id', 'main')}, side {key.upper()}"
            require_side(part.get(key), allowed, where)


def require_side(side, allowed, where):
    inflation = side.get("inflation") if isinstance(side, dict) else None
    mode = inflation.get("mode") if isinstance(inflation, dict) else None
    modes.require(mode, allowed, where)
    if side.get("pins") and mode not in modes.DIRECT:
        raise ValueError(f"{where} requires a Direct Membrane for constrained field pins.")
