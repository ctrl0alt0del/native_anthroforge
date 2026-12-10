"""Graph control channels (specification_052 Q51, architecture_052 A8): each control's
displacement and cross-section scale as numeric properties at
`["construction", "controls", <ControlKey text>, field]`.

Every control of the built graph has its channels, edited or not: the construction's derived
`keys` lists them. A write stores the value sparsely, so a channel set back to rest leaves no
record. Drivers write these authored values through the ordinary property path.
"""

from collections.abc import Iterator
from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core.graph_controls import ControlKey, parse
from anthroforge.core.numeric_properties import NumericDescriptor, PropertyRef
from anthroforge.native.bone_skin import REST_CONTROL

from . import graph_control_keys as control_keys

ROOT = ("construction", "controls")
FIELDS = {"dx": (0, "LENGTH"), "dy": (1, "LENGTH"), "dz": (2, "LENGTH"), "scale": (6, "SCALAR")}


def descriptors(item: Any) -> Iterator[NumericDescriptor]:
    value = getattr(item, "construction", None)
    for key in () if value is None else value.keys:
        for field in FIELDS:
            yield descriptor(item.id, key, field)


def descriptor(target: str, key: ControlKey, field: str) -> NumericDescriptor:
    label = f"Control {key.text()} / {field}"
    return NumericDescriptor(
        PropertyRef(target, (*ROOT, key.text(), field)), label, "REAL", FIELDS[field][1]
    )


def addressed(item: Any, path: tuple[str, ...]) -> NumericDescriptor:
    """The channel a path names; the control must be in the built graph."""
    key, field = channel(item, path)
    return descriptor(item.id, key, field)


def channel(item: Any, path: tuple[str, ...]) -> tuple[ControlKey, str]:
    value = getattr(item, "construction", None)
    if value is None or len(path) != 4 or path[:2] != ROOT or path[3] not in FIELDS:
        raise ValueError("This is not an eligible numerical property.")
    key = parse(path[2])
    if key not in value.keys:
        raise ValueError(f"Graph control {path[2]} is not in the built graph.")
    return key, path[3]


def owns(path: tuple[str, ...]) -> bool:
    return path[:2] == ROOT


def read(item: Any, reference: PropertyRef) -> float:
    key, field = channel(item, reference.path)
    row = dict(item.construction.controls).get(key, REST_CONTROL)
    return float(row[FIELDS[field][0]])


def changed(session: Any, item: Any, updates: tuple[tuple[PropertyRef, Any], ...]) -> Any:
    """The item with the channels set, a mirrored bone's twins following, and its control
    values kept sparse in key order."""
    from . import graph_control_edits

    value = item.construction
    before = control_keys.dense(value.keys, value.controls)
    rows = np.array(before, float)
    for reference, number in updates:
        key, field = channel(item, reference.path)
        rows[value.keys.index(key), FIELDS[field][0]] = float(number)
    asset = session.resources.meshes[item.primitive.source]  # A session or a formula context.
    rows = graph_control_edits.symmetrized(session.engine, asset, value, before, rows)
    edited = control_keys.sparse(value.keys, rows)
    return replace(item, construction=replace(value, controls=edited))
