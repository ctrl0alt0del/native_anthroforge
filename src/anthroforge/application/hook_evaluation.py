"""Hook offsets added at evaluation, never written into authored data (specification_052 §6).

Each bound element moves by strength x weight x (H . B^-1 . p - p), where H is the hook's world
frame and B its frame when the element was linked. The offsets of several hooks add, each
computed from the same authored position."""

from typing import Any

import numpy as np

from anthroforge.core.construction import Control
from anthroforge.core.entities import IDENTITY
from anthroforge.core.hooks import ElementRef, HookBinding
from anthroforge.native import construction as native

from .object_frames import Frames

Bound = tuple[Control, HookBinding]


def bound(document: Any, target: str) -> tuple[Bound, ...]:
    """Every enabled hook binding that moves an element of the target object."""
    return tuple(
        (control, binding)
        for control in document.controls
        if control.enabled and control.strength
        for binding in control.bindings
        if binding.element.target == target
    )


def offset(engine: Any, document: Any, elements: dict[ElementRef, Any], cancel: int = 0) -> Any:
    """World positions of the given elements after every hook bound to them."""
    keys = list(elements)
    authored = np.array([elements[k] for k in keys], dtype=float).reshape((-1, 3))
    moved = authored.copy()
    targets = {k.target for k in keys}
    for control, rows in by_hook(document, targets, keys):
        moved += hooked(engine, document, control, authored, rows, cancel) - authored
    return {key: tuple(moved[i].tolist()) for i, key in enumerate(keys)}


def by_hook(document: Any, targets: set[str], keys: list[ElementRef]) -> list[Any]:
    index = {key: i for i, key in enumerate(keys)}
    groups = []
    for control in {c.id: c for t in targets for c, _ in bound(document, t)}.values():
        rows = [(index[b.element], b) for b in control.bindings if b.element in index]
        groups.append((control, rows))
    return groups


def hooked(
    engine: Any, document: Any, control: Control, authored: Any, rows: Any, cancel: int
) -> Any:
    """The authored positions with this hook's effect on its bound rows, one batch per bind."""
    frame, result = Frames(engine, document).world(control.id), authored.copy()
    for bind, group in by_bind(rows).items():
        indices = [index for index, _ in group]
        weights = [binding.weight for _, binding in group]
        transform = relative(engine, frame, bind)
        result[indices] = native.weighted_hook(
            engine, authored[indices], transform, weights, control.strength, cancel
        )
    return result


def by_bind(rows: Any) -> dict[tuple[float, ...], list[Any]]:
    groups: dict[tuple[float, ...], list[Any]] = {}
    for index, binding in rows:
        groups.setdefault(binding.bind, []).append((index, binding))
    return groups


def relative(engine: Any, frame: Any, bind: tuple[float, ...]) -> tuple[float, ...]:
    """H . B^-1: the hook's motion since the element was linked."""
    return native.matrix(engine, frame, native.matrix(engine, bind, IDENTITY, relative=True))
