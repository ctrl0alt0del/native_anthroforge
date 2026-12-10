"""Graph frames of a graph SCP (architecture_052 A4): one rigid frame per graph control, at rest
and deformed by the control values, in the SCP's local frame.

The frames come from the native skinning's own per-sample frames, so a control's deformed frame
carries the bend its neighbours' motion gives it, exactly as the surface does. A control's
origin is its graph point, moved by its displacement; its axes are a basis of the rest branch
tangent, turned by the skinning rotation of the nearest sample on the first branch that lists
the control. Joints (stage C) and graph-control hooks read these frames; none re-runs MCS.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.core.graph_controls import ControlKey
from anthroforge.native import bone_skin
from anthroforge.native.bone_graph import BuiltGraph

from . import graph_control_keys as control_keys


@dataclass(frozen=True)
class GraphFrames:
    """Per graph control, 4 x 4 frames in key order; samples keeps the native per-sample frames."""

    keys: tuple[ControlKey, ...]
    rest: NDArray[Any]
    deformed: NDArray[Any]
    samples: bone_skin.SampleFrames

    def frame(self, key: ControlKey, deformed: bool = True) -> NDArray[Any]:
        if key not in self.keys:
            raise ValueError(f"Graph control {key.text()} is not in the built graph.")
        frames: NDArray[Any] = self.deformed if deformed else self.rest
        return np.asarray(frames[self.keys.index(key)])


def control_frames(graph: BuiltGraph, values: Any) -> GraphFrames:
    """values: one CONTROL_FIELDS row per graph control, in the built graph's control order."""
    rows = np.asarray(values, float).reshape(-1, len(bone_skin.CONTROL_FIELDS))
    samples = bone_skin.frames(graph, rows)
    nearest = control_samples(graph.arrays)
    points = np.asarray(graph.arrays["control_points"], float)
    bases = np.array([basis(t) for t in graph.arrays["tangents"][nearest]])
    rest = _frames(bases, points)
    deformed = _frames(samples.rotation[nearest] @ bases, points + rows[:, :3])
    return GraphFrames(control_keys.keys(graph.arrays), rest, deformed, samples)


def control_samples(arrays: dict[str, Any]) -> NDArray[np.int64]:
    """Per control, the global sample nearest it on the first branch that lists it."""
    found = np.full(len(arrays["control_kind"]), -1, np.int64)
    offsets, ids, arcs = arrays["control_offsets"], arrays["control_ids"], arrays["control_arc"]
    for branch in range(len(offsets) - 1):
        for entry in range(offsets[branch], offsets[branch + 1]):
            if found[ids[entry]] < 0:
                found[ids[entry]] = _nearest(arrays, branch, arcs[entry])
    if (found < 0).any():
        raise ValueError("A graph control lies on no branch.")
    return found


def _nearest(arrays: dict[str, Any], branch: int, arc: float) -> int:
    first, last = arrays["sample_offsets"][branch], arrays["sample_offsets"][branch + 1]
    return int(first + np.argmin(np.abs(arrays["arc"][first:last] - arc)))


def basis(tangent: Any) -> NDArray[Any]:
    """Columns: the unit tangent and two unit axes across it, right-handed and deterministic."""
    length = np.linalg.norm(tangent)
    if length == 0:
        return np.eye(3)  # Coincident samples have no preferred rest orientation.
    x = np.asarray(tangent, float) / length
    reference = np.eye(3)[int(np.argmin(np.abs(x)))]
    y = np.cross(x, reference)
    y /= np.linalg.norm(y)
    return np.column_stack([x, y, np.cross(x, y)])


def _frames(rotations: NDArray[Any], origins: NDArray[Any]) -> NDArray[Any]:
    out = np.tile(np.eye(4), (len(origins), 1, 1))
    out[:, :3, :3], out[:, :3, 3] = rotations, origins
    return out
