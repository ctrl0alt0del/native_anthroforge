"""Control value edits on positional arrays (specification_050 §6.1), shared by the graph editor
and the main viewport: one row of CONTROL_FIELDS per control of a built graph.

Each returns new values and leaves its input unchanged. Mirroring is applied afterwards by
graph_mirroring.symmetrize; an FK turn at a midline control keeps only its turn about the plane
normal (midline_turn).
"""

from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.native import bone_skin
from anthroforge.native.bone_graph import BuiltGraph
from anthroforge.native.bone_mirror import Plane

from .rotation_vectors import compose


def moved(values: Any, control: int, delta: Any) -> NDArray[Any]:
    """Values with control displaced by a vector."""
    result = _copy(values, control)
    result[control, 0:3] += np.asarray(delta, float)
    return result


def turned(values: Any, control: int, turn: Any) -> NDArray[Any]:
    """Values with a rotation vector composed onto control's own rotation."""
    result = _copy(values, control)
    result[control, 3:6] = compose(turn, result[control, 3:6])
    return result


def scaled(values: Any, control: int, factors: Any) -> NDArray[Any]:
    """Values with control's uniform, width and thickness scales multiplied."""
    result = _copy(values, control)
    result[control, 6:9] *= np.asarray(factors, float)
    return result


def fk_turned(built: BuiltGraph, values: Any, control: int, turn: Any, root: int) -> NDArray[Any]:
    """Values after an FK turn at control away from root. Refused inside a loop."""
    if bone_skin.in_loop(built)[control]:
        raise ValueError("FK rotation is unavailable inside a loop of the graph.")
    return bone_skin.fk_rotate(built, _copy(values, control), control, turn, root)


def midline_turn(plane: Plane | None, twins: Any, control: int, rotation: Any) -> NDArray[Any]:
    """An FK turn at a midline control of a mirrored graph keeps only its part about the normal."""
    turn = np.asarray(rotation, float)
    if plane is None or twins is None or int(twins[control]) != control:
        return turn
    normal = np.asarray(plane.normal, float)
    result: NDArray[Any] = np.dot(turn, normal) * normal
    return result


def _copy(values: Any, control: int) -> NDArray[Any]:
    result = np.array(values, float)
    if not 0 <= control < len(result):
        raise ValueError("No such control in the graph.")
    return result
