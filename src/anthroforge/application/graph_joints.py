"""Graph-to-graph joint frames, capture and kernel records (specification_052 §5, architecture_052
§4.2 and A10).

A joint frame sits at a graph control. Its primary axis is the lever arm, from the far end of the
control's branch to the control. At rest its secondary axis comes from the branch tangent's frame.
When the graph deforms, the frame turns by the lever's minimal rotation (the swing), then by the
twist about the deformed lever that best carries the controls off the control's own branch, then
by the control's own authored turn. An edit inside the branch, which moves neither end of the
lever, does not swing it; a rigid turn of the whole graph turns the frame by exactly that turn,
roll included (the swing alone lost the roll: a 10° pelvis turn moved the right hip 1.4°). A
single-branch graph has no off-branch controls and keeps the swing. The twist is zero at rest.
The 0.5.0 prototype's short-branch tangent turned L4 by 31° for a 5 mm handle lift, and an MCS
branch's end tangent curls into the cap (76° off the lever on the capsule fixture), so the
skinning frame at an end control is not used. The two cross axes carry the control's section
scale, as the surface does, so a thicker parent pushes its child out.

A parent publishes every control frame as four points, its origin and three axis tips, in its
geometry frame. The kernel's graph rule reads them through the parent's pose, reflection and
geometry offset, as it reads a surface. The binding keeps the joint point in both control frames
and the child's control frame relative to the parent's, captured where the child stands. Dispatch
resolves the control indices and the child's current frame into the kernel record.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.core.graph_controls import ControlKey
from anthroforge.native.bone_graph import BuiltGraph

from . import graph_frames
from .graph_frames import GraphFrames

LEVER = 1e-9  # Shorter lever arms (a control at its branch's far end) use the tangent instead.
PARENT, CHILD, POINT, ANCHOR, TURN_T, TURN_N = 0, 1, 15, 18, 21, 24  # Binding layout.


@dataclass(frozen=True)
class JointFrames:
    """Per control, in the SCP's geometry frame: origin and axes (columns: lever, roll, third;
    the last two scaled by the control's section scale)."""

    keys: tuple[ControlKey, ...]
    origins: NDArray[Any]
    axes: NDArray[Any]

    def points(self) -> NDArray[Any]:
        """The published frame buffer: origin and three axis tips per control."""
        tips = self.origins[:, None, :] + np.swapaxes(self.axes, 1, 2)
        points: NDArray[Any] = np.concatenate([self.origins[:, None, :], tips], axis=1)
        return points.reshape(-1, 3)

    def index(self, key: ControlKey) -> int:
        if key not in self.keys:
            raise ValueError(f"Joint control {key.text()} is no longer in the graph; recapture.")
        return self.keys.index(key)


def joint_frames(graph: BuiltGraph, frames: GraphFrames, values: Any) -> JointFrames:
    """values: the control rows the frames were deformed with, in control order."""
    samples, near = frames.samples, graph_frames.control_samples(graph.arrays)
    far = far_samples(graph.arrays["sample_offsets"], samples.rest, near)
    rest_lever = frames.rest[:, :3, 3] - samples.rest[far]
    lever = frames.deformed[:, :3, 3] - samples.current[far]
    long = np.linalg.norm(rest_lever, axis=1) > LEVER  # A short lever keeps the skinning frame.
    rest = lever_bases(rest_lever[long], frames.rest[long, :3, 1], frames.rest[long, :3, 2])
    swings = minimal(rest_lever[long], lever[long])
    carried = twisted(graph.arrays, frames, near, far, np.flatnonzero(long), swings)
    turns = rotations(np.asarray(values, float)[long, 3:6]) @ carried
    axes = frames.deformed[:, :3, :3].copy()
    axes[long] = turns @ rest
    axes[:, :, 1:] *= np.sqrt(samples.width[near] * samples.thickness[near])[:, None, None]
    return JointFrames(frames.keys, frames.deformed[:, :3, 3], axes)


def twisted(arrays: Any, frames: GraphFrames, near: Any, far: Any, controls: Any,
            swings: Any) -> NDArray[Any]:
    """Each control's swing followed by its twist (Q6): offsets from the lever's far end of every
    control off the control's home branch, rest offsets carried by the swing."""
    rest, current = frames.rest[:, :3, 3], frames.deformed[:, :3, 3]
    home = home_branches(arrays, near)
    carried = np.array(swings, float)
    for i, c in enumerate(controls):
        others = np.flatnonzero(~home[c])
        if len(others):
            start = (rest[others] - frames.samples.rest[far[c]]) @ swings[i].T
            end = current[others] - frames.samples.current[far[c]]
            carried[i] = twist(start, end, current[c] - frames.samples.current[far[c]]) @ swings[i]
    return carried


def home_branches(arrays: Any, near: Any) -> NDArray[np.bool_]:
    """Per control, which controls lie on the branch that holds its own sample."""
    offsets, ids = arrays["control_offsets"], arrays["control_ids"]
    members = np.zeros((len(offsets) - 1, len(near)), bool)
    for branch in range(len(offsets) - 1):
        members[branch, ids[offsets[branch] : offsets[branch + 1]]] = True
    branch = np.searchsorted(arrays["sample_offsets"], near, side="right") - 1
    home: NDArray[np.bool_] = members[branch]
    return home


def twist(start: Any, end: Any, lever: Any) -> NDArray[Any]:
    """The rotation about the lever that best turns the start offsets onto the end offsets, both
    projected across the lever (unweighted least squares; zero when they are collinear)."""
    length = np.linalg.norm(lever)
    if length <= LEVER:
        return np.eye(3)
    axis = lever / length
    start = start - np.outer(start @ axis, axis)
    end = end - np.outer(end @ axis, axis)
    angle = np.arctan2(np.sum(np.cross(start, end) @ axis), np.sum(start * end))
    turn: NDArray[Any] = rotations((angle * axis)[None])[0]
    return turn


def far_samples(offsets: Any, rest: Any, near: NDArray[np.int64]) -> NDArray[np.int64]:
    """Per control, the end sample of its branch farther from it, at rest."""
    branch = np.searchsorted(offsets, near, side="right") - 1
    first, last = offsets[branch], offsets[branch + 1] - 1
    to_first = np.linalg.norm(rest[first] - rest[near], axis=1)
    return np.where(to_first >= np.linalg.norm(rest[last] - rest[near], axis=1), first, last)


def lever_bases(lever: Any, roll: Any, fallback: Any) -> NDArray[Any]:
    """Right-handed columns: the unit lever, the roll axis across it, and their cross product."""
    x = lever / np.linalg.norm(lever, axis=1)[:, None]
    y = roll - x * np.einsum("ij,ij->i", roll, x)[:, None]
    flat = np.linalg.norm(y, axis=1) <= 1e-9
    y[flat] = np.cross(fallback[flat], x[flat])
    y /= np.linalg.norm(y, axis=1)[:, None]
    return np.stack([x, y, np.cross(x, y)], axis=2)


def rotations(vectors: Any) -> NDArray[Any]:
    """Rotation matrices of rotation vectors, as the skinning turns a control."""
    angle = np.linalg.norm(vectors, axis=1)[:, None, None]
    k = skew(vectors / np.where(angle[:, :, 0] > 0, angle[:, :, 0], 1.0))
    return np.asarray(np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * (k @ k))


def minimal(start: Any, end: Any) -> NDArray[Any]:
    """The smallest rotations taking each start direction to its end direction."""
    a = start / np.linalg.norm(start, axis=1)[:, None]
    b = end / np.linalg.norm(end, axis=1)[:, None]
    k, c = skew(np.cross(a, b)), np.einsum("ij,ij->i", a, b)
    turn = np.eye(3) + k + (k @ k) / np.maximum(1 + c, 1e-12)[:, None, None]
    opposite = c <= -1 + 1e-9  # Half turns about an axis across the start direction.
    count = int(opposite.sum())
    across = lever_bases(
        a[opposite], np.tile((0.0, 0.0, 1.0), (count, 1)), np.tile((0.0, 1.0, 0.0), (count, 1))
    )
    turn[opposite] = 2 * np.einsum("ij,ik->ijk", across[:, :, 1], across[:, :, 1]) - np.eye(3)
    return np.asarray(turn)


def skew(v: Any) -> NDArray[Any]:
    out = np.zeros((len(v), 3, 3))
    out[:, 0, 1], out[:, 0, 2], out[:, 1, 2] = -v[:, 2], v[:, 1], -v[:, 0]
    return np.asarray(out - np.swapaxes(out, 1, 2))


def automatic(parent_world: Any, child_world: Any, parent: JointFrames, child: JointFrames) -> Any:
    """The closest parent-child control pair in world space (Q19), as two control indices."""
    a, b = transformed(parent_world, parent.origins), transformed(child_world, child.origins)
    distances = np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2)
    pair = np.unravel_index(int(np.argmin(distances)), distances.shape)
    return int(pair[0]), int(pair[1])


def binding(
    parent_world: Any, child_world: Any, parent: JointFrames, child: JointFrames, pair: Any
) -> NDArray[Any]:
    """The 28-double binding that keeps the child where it stands. Worlds map geometry to world:
    reflection (mirror-instance parents), pose and geometry offset."""
    p, c = pair
    origin, axis = support(parent_world, parent, p)
    target = (origin + transformed(child_world, child.origins[c : c + 1])[0]) / 2
    own = np.linalg.solve(child_world[:3, :3], target - child_world[:3, 3])
    turn = kernel_basis(axis[0], axis[2]).T @ rotation(child_world) @ unit_columns(child.axes[c])
    point = np.linalg.solve(axis.T, target - origin)
    return packed(pair, point, np.linalg.solve(child.axes[c], own - child.origins[c]), turn)


def support(world: Any, frames: JointFrames, index: int) -> tuple[NDArray[Any], NDArray[Any]]:
    """A control's world origin and scaled axes (rows), from its published points."""
    tips = transformed(world, frames.points()[4 * index : 4 * index + 4])
    return tips[0], tips[1:] - tips[0]


def packed(pair: Any, point: Any, anchor: Any, turn: Any) -> NDArray[Any]:
    out = np.zeros(28)
    out[PARENT], out[CHILD] = pair
    out[POINT : POINT + 3], out[ANCHOR : ANCHOR + 3] = point, anchor
    out[TURN_T : TURN_T + 3], out[TURN_N : TURN_N + 3] = turn[0], turn[2]
    return out


def record(binding: Any, pair: Any, child: JointFrames, offset: Any) -> NDArray[Any]:
    """The kernel record: control indices resolved, and the child's anchor and turn taken from
    its current control frame, so a reshaped child stays seated."""
    p, c = pair
    out = np.array(binding, float)
    out[PARENT], out[CHILD] = p, c
    own = child.origins[c] + child.axes[c] @ out[ANCHOR : ANCHOR + 3]
    turn = rows(out[TURN_T : TURN_T + 3], out[TURN_N : TURN_N + 3]) @ unit_columns(child.axes[c]).T
    out[ANCHOR : ANCHOR + 3] = own + np.asarray(offset, float)
    out[TURN_T : TURN_T + 3], out[TURN_N : TURN_N + 3] = turn[0], turn[2]
    return out


def transformed(matrix: Any, points: Any) -> NDArray[Any]:
    return np.asarray(np.asarray(points, float) @ matrix[:3, :3].T + matrix[:3, 3])


def rotation(matrix: Any) -> NDArray[Any]:
    """The kernel's rotation of a pose: columns divided by signed scales."""
    linear = matrix[:3, :3]
    sign = -1.0 if np.linalg.det(linear) < 0 else 1.0
    return np.asarray(linear / (sign * np.linalg.norm(linear, axis=0)))


def unit_columns(axes: Any) -> NDArray[Any]:
    return np.asarray(axes / np.linalg.norm(axes, axis=0))


def rows(t: Any, n: Any) -> NDArray[Any]:
    """A rotation from its first and third rows, as the kernel's follow rule rebuilds it."""
    basis = kernel_basis(t, n)
    return np.asarray(basis.T)


def kernel_basis(tangent: Any, normal: Any) -> NDArray[Any]:
    """vector.hpp basis(): columns t, b, n, with its fallbacks for degenerate input."""
    t = _unit(tangent, (1.0, 0.0, 0.0))
    axis = np.array((0.0, 0.0, 1.0) if abs(t[2]) <= 0.99 else (0.0, 1.0, 0.0))
    n = _unit(normal - t * np.dot(normal, t), axis - t * np.dot(axis, t))
    b = _unit(np.cross(n, t), (0.0, 1.0, 0.0))
    return np.column_stack([_unit(np.cross(b, n), (1.0, 0.0, 0.0)), b, n])


def _unit(value: Any, fallback: Any) -> NDArray[Any]:
    vector = np.asarray(value if np.linalg.norm(value) > 1e-6 else fallback, float)
    length = np.linalg.norm(vector)
    return np.array((1.0, 0.0, 0.0)) if length <= 1e-12 else np.asarray(vector / length)
