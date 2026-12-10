"""Viewport edits of a graph SCP's control values (specification_052 §4.2).

capture() reads what a gesture edits: the SCP's control values in built-graph order, with the
graph, its node frames and the FK root. gesture() turns gizmo totals, already in the SCP's own
frame, into new values as the editor's Shape mode does. set_controls() is the `graph.controls.set`
command: it writes the given rows, mirrors them on a mirrored graph and stores the edited rows
sparsely. A drag runs it inside one transaction, so a finished drag is one undo step.
"""

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.core.graph_controls import ControlKey, parse
from anthroforge.native import bone_skin
from anthroforge.native.bone_graph import BuiltGraph
from anthroforge.native.bone_mirror import Plane

from . import construction_tasks as tasks
from . import graph_control_keys as control_keys
from . import graph_control_values as edits
from . import graph_mirroring as mirroring
from . import graph_scp as scp
from . import graph_skin_cache
from .graph_constructions import root_index
from .graph_proposals import construction

if TYPE_CHECKING:
    from .session import Session

MOVE, ROTATE, SCALE = "Move", "Rotate", "Scale"


@dataclass(frozen=True)
class ControlEdit:
    keys: tuple[ControlKey, ...]
    values: NDArray[Any]
    built: BuiltGraph
    axes: NDArray[Any]  # Node frame rows per control: tangent, width, thickness.
    rotation: str
    root: int
    plane: Plane | None  # Set on a mirrored graph.
    twins: NDArray[Any] | None


def capture(session: "Session", entity: str) -> ControlEdit:
    item = session.document.entity(entity)
    value, asset = construction(item), _asset(session, item)
    built = graph_skin_cache.built(session.engine, asset, value)
    axes = graph_skin_cache.binding(session.engine, asset, value).axes()
    root = root_index(built.arrays, value)
    fixed = bone_skin.fk_root(built) if root is None else root
    plane, twins = _mirror(asset, value, built)
    values = control_keys.dense(value.keys, value.controls)
    return ControlEdit(value.keys, values, built, axes, value.rotation, fixed, plane, twins)


def gesture(edit: ControlEdit, control: int, mode: str, amount: Any) -> NDArray[Any]:
    """Values after a gesture at control: a move vector, a rotation vector or scale factors
    (centre uniform, else width and thickness), all in the SCP's frame."""
    if mode == MOVE:
        return edits.moved(edit.values, control, amount)
    if mode == SCALE:
        return edits.scaled(edit.values, control, amount)
    if edit.rotation != scp.FK:
        return edits.turned(edit.values, control, amount)
    turn = edits.midline_turn(edit.plane, edit.twins, control, amount)
    return edits.fk_turned(edit.built, edit.values, control, turn, edit.root)


def set_controls(session: "Session", entity: str, controls: dict[str, Any]) -> dict[str, Any]:
    """Set control rows by key text; other controls keep their values."""
    item = session.editable(entity)
    value, asset = construction(item), _asset(session, item)
    before = control_keys.dense(value.keys, value.controls)
    after = symmetrized(
        session.engine, asset, value, before, _written(value.keys, before, controls)
    )
    stored = replace(value, controls=control_keys.sparse(value.keys, after))
    session.replace_entities({entity: replace(item, construction=stored)})
    tasks.edited(session, {entity})
    return {"controls": len(stored.controls)}


def symmetrized(engine: Any, asset: Any, value: Any, before: Any, after: Any) -> NDArray[Any]:
    """Dense control values `after` with a mirrored bone's twins kept symmetric (§5.3), as
    every write of control values must: the editor, `graph.controls.set`, properties, drivers."""
    plane, twins = _mirror(asset, value, graph_skin_cache.built(engine, asset, value))
    return after if plane is None else mirroring.symmetrize(plane, twins, before, after)


def _written(keys: tuple[ControlKey, ...], before: Any, controls: dict[str, Any]) -> NDArray[Any]:
    after = np.array(before, float)
    for text, row in controls.items():
        key = parse(text)
        if key not in keys:
            raise ValueError(f"Graph control {text} is not in the built graph.")
        values = np.asarray(row, float).reshape(-1)
        if values.shape != (len(bone_skin.CONTROL_FIELDS),) or not np.isfinite(values).all():
            raise ValueError(f"Graph control {text} needs nine finite values.")
        after[keys.index(key)] = values
    return after


def _asset(session: "Session", item: Any) -> Any:
    if item.primitive is None:
        raise ValueError(f"{item.name} is not a graph SCP.")
    return session.assets[item.primitive.source]


def _mirror(asset: Any, value: Any, built: BuiltGraph) -> tuple[Plane | None, Any]:
    mirror = graph_skin_cache.source(asset).preparation.mirror
    if not value.mirrored or mirror is None:
        return None, None
    return mirror.plane, built.control_twins()
