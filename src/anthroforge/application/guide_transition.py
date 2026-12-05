"""Certify a private piecewise-linear path between exact guide publication endpoints."""

from collections.abc import Iterable, Iterator, Sequence
from typing import Any

import numpy as np

from anthroforge.core.mesh_normals import vertex_normals
from anthroforge.native.kinetic import MILESTONES, ContactRejection, Facade


def certified(solver: Facade, start: Any, interiors: Iterable[Any], end: Any) -> bool:
    try:
        previous = start
        for state in interiors:
            solver.step(previous, state, verify=True)
            previous = state
        solver.step(previous, end, verify=True)
        return True
    except ContactRejection:
        return False


def replay_path(start: Any, end: Any, capture: Any, interiors: Sequence[Any]) -> Iterator[Any]:
    count = len(capture)
    initial_offset = start[:count] - capture
    for k, guide in enumerate(interiors, 1):
        fraction = k / MILESTONES
        state = start + fraction * (end - start)
        state[:count] = guide + (1 - fraction) * initial_offset
        yield state


def clearance_path(solver: Facade, poses: tuple[Any, ...], directions: tuple[Any, ...],
                   fraction: float) -> Iterator[Any]:
    for pose, direction in zip(poses, directions, strict=True):
        state = pose.copy()
        state[:solver.guides] += fraction * direction
        solver.step(pose, state)
        yield state


def certify(solver: Facade, start: Any, end: Any, capture: Any, interiors: Sequence[Any]) -> None:
    if certified(solver, start, (), end):
        return
    if interiors and certified(solver, start, replay_path(start, end, capture, interiors), end):
        return
    n = solver.guides
    faces = solver.faces[solver.faces[:, 0] < n]
    travel = np.linalg.norm(end[:n] - start[:n], axis=1, keepdims=True)
    poses = (start, end)
    directions = tuple(travel * vertex_normals(pose[:n], faces) for pose in poses)
    for divisor in (8, 4, 2, 1):
        path = clearance_path(solver, poses, directions, 1 / (MILESTONES * divisor))
        if certified(solver, start, path, end):
            return
    raise ContactRejection("Kinetic Facade could not certify a safe path to the edited guide.")
