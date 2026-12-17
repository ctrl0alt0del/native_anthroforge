"""Inflation identity and source capabilities shared by editing and archive admission."""

DIRECT = (
    "EDGE_BAND", "BETA", "SUPERELLIPSE", "SCREENED_POISSON", "IMPLICIT_LOBES", "MEDIAL_SPOKES"
)
DIRECTIONAL = frozenset(("BETA", "SUPERELLIPSE"))
GRID = frozenset(("CTRL_POINT", "DISTRIBUTED", "SECTION_PROFILE"))
SHELL = frozenset((*DIRECT, "NORMAL"))
HEIGHT_SMOOTHING = GRID.union(DIRECT)
TWO_SIDED = GRID.union(DIRECT)
POINT = frozenset(("RADIAL",))
CURVE = frozenset(("PROFILE",))
ALL = SHELL | GRID | POINT | CURVE


def surface(kind: str, closed: bool) -> frozenset[str]:
    modes = {"NORMAL"}
    if kind != "PATCH":
        modes.update(("CTRL_POINT", "DISTRIBUTED"))
    if kind == "LOFT" and not closed:
        modes.add("SECTION_PROFILE")
    return frozenset(modes)


def require(mode: object, allowed: frozenset[str], location: str) -> None:
    if isinstance(mode, str) and mode in allowed:
        return
    value = repr(mode) if mode is not None else "missing"
    raise ValueError(f"{location} has unsupported inflation strategy {value}.")
