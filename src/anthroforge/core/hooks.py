"""Standalone hook bindings: elements of construction objects a hook moves (specification_052 §6).

A hook is the `Control` record, which keeps that name until the project format changes
(stage E). Its bindings live in the hook, never in the objects they move. The effect is added at
evaluation and is never written into authored data."""

from dataclasses import dataclass
from math import isfinite

from .entities import IDENTITY, validate_matrix
from .graph_controls import parse

ELEMENT_KINDS = ("CURVE", "POINT", "GRAPH")
CURVE_PARTS = ("point", "left", "right")


@dataclass(frozen=True, slots=True)
class ElementRef:
    """One hookable element. CURVE: `part` is "<curve point id>:point|left|right". POINT: the
    whole free Point, with no part. GRAPH: a graph SCP's control, `part` its key text."""

    kind: str
    target: str
    part: str = ""

    def __post_init__(self) -> None:
        if self.kind not in ELEMENT_KINDS or not self.target:
            raise ValueError("A hook element needs a known kind and a target object.")
        if self.kind == "POINT" and self.part:
            raise ValueError("A hooked Point is bound whole, without a part.")
        if self.kind == "CURVE" and curve_part(self.part)[1] not in CURVE_PARTS:
            raise ValueError("A hooked curve element must name a point, left or right handle.")
        if self.kind == "GRAPH":
            parse(self.part)


def curve_part(part: str) -> tuple[str, str]:
    """The curve point id and the bound part of a CURVE element."""
    point, _, name = part.rpartition(":")
    return point, name


@dataclass(frozen=True, slots=True)
class HookBinding:
    element: ElementRef
    weight: float = 1.0
    bind: tuple[float, ...] = IDENTITY  # The hook's world frame when the element was linked.

    def __post_init__(self) -> None:
        validate_matrix(self.bind)
        if not isfinite(self.weight) or not 0 <= self.weight <= 1:
            raise ValueError("A hook binding weight must be between zero and one.")


def validate_bindings(bindings: tuple[HookBinding, ...], kind: str, strength: float) -> None:
    if bindings and kind != "HOOK":
        raise ValueError("Only a hook binds elements.")
    if len({b.element for b in bindings}) != len(bindings):
        raise ValueError("A hook binds each element once.")
    if not isfinite(strength) or not 0 <= strength <= 1:
        raise ValueError("Hook strength must be between zero and one.")


def validate_follow(follow: str, part: str, kind: str) -> None:
    """A hook may follow one graph control: `follow` is the graph SCP, `part` its key text."""
    if not part:
        return
    if kind != "HOOK" or not follow:
        raise ValueError("Only a hook follows a graph control, of a named graph SCP.")
    parse(part)


def bound_targets(bindings: tuple[HookBinding, ...]) -> frozenset[str]:
    return frozenset(b.element.target for b in bindings)
