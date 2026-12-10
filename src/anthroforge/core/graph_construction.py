"""A graph SCP's authored work (specification_052 §4.1, architecture_052 §2).

The SCP's asset holds what is not edited in place: the prepared mesh, the raw graph and the
Prepare settings. These document fields hold the rest, so undo, saving and drivers work on
ordinary document data; the built graph, rest surface, binding and mesh are derived from both.

`keys` is the one derived value kept here: the built graph's control identities, set wherever
the graph is built. It lets validation, property discovery and references to controls check a
control's existence without reading the asset.
"""

from dataclasses import dataclass
from math import isfinite
from typing import Any

from .graph_controls import ControlKey

Edge = tuple[int, int, float]  # A point on a raw graph edge: node a, node b (a < b), t from a.
Slide = tuple[Edge, Edge]  # A slid handle: the edge it sits on, and the edge of its even position.
ControlValue = tuple[float, ...]  # One row of bone_skin.CONTROL_FIELDS.
CONTROL_WIDTH = 9
ROTATIONS = ("local", "fk")


@dataclass(frozen=True, slots=True)
class GraphRules:
    """Designer rules on raw node ids, as the graph editor's Graph stage authors them."""

    rank: int = 0
    tidy: float = 2.0
    step: float = 0.012
    smooth: int = 6
    control_spacing: float = 0.09
    protect: tuple[int, ...] = ()
    suppress: tuple[int, ...] = ()
    collapse: tuple[int, ...] = ()
    slides: tuple[Slide, ...] = ()


@dataclass(frozen=True, slots=True)
class GraphConstruction:
    threshold: float  # Detail level.
    faces: int  # Rest surface face target.
    smooth: int  # Rest surface smoothing iterations.
    keys: tuple[ControlKey, ...]  # The built graph's controls, in control order (derived).
    rules: GraphRules = GraphRules()
    mirrored: bool = False
    controls: tuple[tuple[ControlKey, ControlValue], ...] = ()  # Edited controls only.
    rotation: str = "local"  # The editor's rotation mode, kept for the next edit.
    fk_root: ControlKey | None = None  # None: the automatic root.

    keep_percent: float | None = None

    def __post_init__(self) -> None:
        if not isfinite(self.threshold) or self.threshold < 0 or self.faces < 1 or self.smooth < 0:
            raise ValueError("A graph construction needs a finite detail level and surface sizes.")
        if self.rotation not in ROTATIONS:
            raise ValueError(f"Unknown rotation mode {self.rotation!r}.")
        validate_controls(self.controls, self.keys, self.fk_root)


def validate_controls(controls: Any, keys: tuple[ControlKey, ...], root: Any) -> None:
    named = [key for key, _ in controls]
    if not keys or len(set(keys)) != len(keys) or len(set(named)) != len(named):
        raise ValueError("A graph construction names each of its controls once.")
    missing = set(named) - set(keys) | ({root} - set(keys) if root is not None else set())
    if missing:
        raise ValueError(f"Graph control {min(missing).text()} is not in the built graph.")
    for _, row in controls:
        if len(row) != CONTROL_WIDTH or not all(isfinite(value) for value in row):
            raise ValueError("A graph control value needs nine finite fields.")
        if not all(value > 0 for value in row[6:]):  # Checked before the edit commits.
            raise ValueError("A graph control's scale, width and thickness must be positive.")
