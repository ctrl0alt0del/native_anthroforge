"""Transform properties expose canonical metres/radians through native TRS adapters."""

from collections.abc import Iterator
from dataclasses import replace
from math import degrees, radians, ulp
from typing import Any

from anthroforge.core.numeric_properties import NumericDescriptor, PropertyRef

from .object_frames import Frames
from .transform_policy import object_reason, require_object_transform

GROUPS = {"position": (0, "LENGTH"), "rotation": (3, "ANGLE"), "scale": (6, "SCALAR")}


def descriptors(item: Any) -> Iterator[NumericDescriptor]:
    yield volume_descriptor(item)
    for scope in ("transform", "world_transform"):
        for group in GROUPS:
            yield channel_descriptor(item, scope, group)


def volume_descriptor(item: Any) -> NumericDescriptor:
    return NumericDescriptor(
        PropertyRef(item.id, ("world_transform", "volume_scale")),
        "World volume scale",
        "REAL",
        "SCALAR",
        1,
        False,
        "Evaluated input only",
    )


def channel_descriptor(item: Any, scope: str, group: str) -> NumericDescriptor:
    reason = object_reason(item)
    return NumericDescriptor(
        PropertyRef(item.id, (scope, group)),
        scope.replace("_", " ").title() + " " + group,
        "REAL",
        GROUPS[group][1],
        3,
        scope == "transform" and not reason,
        reason if scope == "transform" else "Evaluated input only",
        vector=True,
    )


def read(session: Any, reference: PropertyRef, item: Any = None) -> Any:
    item = item or session.document.object(reference.target)
    matrix = item.matrix
    if reference.path[0] == "world_transform":
        matrix = Frames(session.engine, session.document).world(item.id)
    if reference.path[1] == "volume_scale":
        return session.engine.volume_scale(matrix)
    index, _ = GROUPS[reference.path[1]]
    values = tuple(session.engine.decompose(matrix)[index : index + 3])
    if index == 3:
        values = tuple(radians(v) for v in values)
    return values if reference.component is None else values[reference.component]


def changed(session: Any, item: Any, updates: Any) -> Any:
    require_object_transform(item)
    updates = tuple(
        (ref, value) for ref, value in updates if not equivalent(read(session, ref, item), value)
    )
    if not updates:
        return item
    return replace(item, matrix=edited_matrix(session, item, updates))


def equivalent(before: Any, after: Any) -> bool:
    """Ignore decomposition roundoff, without an absolute geometric tolerance. A flat tuple's
    entries share the roundoff of its largest entry: a resolved matrix's zero rotation terms
    carry about 1e-16 once its frame is rotated."""
    if isinstance(before, tuple) and before and isinstance(before[0], tuple):
        return all(equivalent(a, b) for a, b in zip(before, after, strict=True))
    if isinstance(before, tuple):
        scale = max((abs(v) for v in (*before, *after)), default=0.0)
        return all(close(a, b, scale) for a, b in zip(before, after, strict=True))
    return close(before, after, 0.0)


def close(before: float, after: float, scale: float) -> bool:
    return bool(abs(before - after) <= 8 * max(ulp(before), ulp(after), ulp(scale)))


def edited_matrix(session: Any, item: Any, updates: Any) -> tuple[float, ...]:
    values = list(session.engine.decompose(item.matrix))
    for reference, replacement in updates:
        if reference.path[0] != "transform":
            raise ValueError("Evaluated world transforms are read-only formula inputs.")
        index, _ = GROUPS[reference.path[1]]
        components = range(3) if reference.component is None else (reference.component,)
        replacements = replacement if reference.component is None else (replacement,)
        for component, value in zip(components, replacements, strict=True):
            values[index + component] = degrees(value) if index == 3 else value
    return tuple(session.engine.transform_channels(item.matrix, values))
