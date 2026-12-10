"""Graph control identities of a built graph, and control values keyed by them (architecture_052
A2): the editor's positional control rows are a view; files and the document keep sparse values
keyed by `ControlKey`, which survive rebuilds that keep the element."""

from collections import Counter
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.core.graph_controls import ControlKey, KeyControl, MidControl
from anthroforge.native.bone_skin import CONTROL_FIELDS, REST_CONTROL, rest_controls

MID = 2  # control_kind of a mid handle; 0 and 1 are ends and junctions.
Values = tuple[tuple[ControlKey, tuple[float, ...]], ...]


def keys(arrays: dict[str, NDArray[Any]]) -> tuple[ControlKey, ...]:
    """Each built control's identity, in control order."""
    result: list[ControlKey | None] = [None] * len(arrays["control_kind"])
    for control in np.flatnonzero(arrays["control_kind"] != MID):
        key = arrays["key_nodes"][arrays["control_owner"][control]]
        result[control] = KeyControl(int(key))
    shared = Counter(_ends(arrays, b) for b in range(len(arrays["branch_kind"])))
    for branch in range(len(arrays["branch_kind"])):
        for control, key in _branch_handles(arrays, branch, shared).items():
            result[control] = key
    if None in result or len(set(result)) != len(result):
        raise ValueError("The built graph's controls do not have distinct identities.")
    return tuple(key for key in result if key is not None)


def _ends(arrays: dict[str, NDArray[Any]], branch: int) -> tuple[int, int]:
    first, last = (int(arrays["key_nodes"][k]) for k in arrays["branch_keys"][branch])
    return (first, last) if first <= last else (last, first)


def _branch_handles(arrays: Any, branch: int, shared: Counter[Any]) -> dict[int, MidControl]:
    """The branch's mid handles in arc order from its lower key node."""
    start, stop = arrays["control_offsets"][branch], arrays["control_offsets"][branch + 1]
    ids, arc = arrays["control_ids"][start:stop], arrays["control_arc"][start:stop]
    handles = [
        int(c) for c in ids[np.argsort(arc, kind="stable")] if arrays["control_kind"][c] == MID
    ]
    node_a, node_z = _ends(arrays, branch)
    if int(arrays["key_nodes"][arrays["branch_keys"][branch][0]]) != node_a:
        handles.reverse()
    via = _middle_node(arrays, branch) if shared[(node_a, node_z)] > 1 else -1
    return {c: MidControl(node_a, node_z, i, via) for i, c in enumerate(handles)}


def _middle_node(arrays: dict[str, NDArray[Any]], branch: int) -> int:
    path = arrays["paths"][arrays["path_offsets"][branch] : arrays["path_offsets"][branch + 1]]
    return int(path[len(path) // 2])


def sparse(identities: tuple[ControlKey, ...], controls: Any) -> Values:
    """The edited rows of a positional control array, keyed and in key order."""
    rows = np.asarray(controls, np.float64).reshape(len(identities), len(CONTROL_FIELDS))
    rest = np.array(REST_CONTROL)
    edited = (
        (key, row)
        for key, row in zip(identities, rows, strict=True)
        if not np.array_equal(row, rest)
    )
    return tuple(sorted(((key, tuple(float(v) for v in row)) for key, row in edited), key=_order))


def _order(item: tuple[ControlKey, Any]) -> tuple[int, ControlKey]:
    return (isinstance(item[0], MidControl), item[0])  # type: ignore[return-value]


def dense(identities: tuple[ControlKey, ...], values: Values) -> NDArray[Any]:
    """The positional control array for a built graph's identities; every key must exist."""
    index = {key: i for i, key in enumerate(identities)}
    rows = rest_controls(len(identities))
    for key, row in values:
        if key not in index:
            raise ValueError(f"Graph control {key.text()} is not in the built graph.")
        rows[index[key]] = row
    return rows
