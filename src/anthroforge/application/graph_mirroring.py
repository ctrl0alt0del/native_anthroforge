"""Mirrored editing of a mirrored graph (specification §5.3): an edit to one control writes its
twin with the reflected value, and a midline control keeps only its mirror-symmetric part.

Graph mode: designer rules hold both twins, and a rest move puts the twin control at the reflected
target. Shape mode: a control row's displacement is reflected and its rotation vector, an axial
vector, is reflected and negated; scales are shared. On the midline the displacement loses its
component along the plane normal and the rotation keeps only its turn about that normal."""

from dataclasses import replace
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.native.bone_graph import PreparedGraph, Rules
from anthroforge.native.bone_mirror import Plane


def reflect_point(plane: Plane, point: Any) -> NDArray[Any]:
    p, n = np.asarray(point, float), np.asarray(plane.normal, float)
    result: NDArray[Any] = p - 2 * np.dot(p - np.asarray(plane.point, float), n) * n
    return result


def reflect_vector(plane: Plane, vector: Any) -> NDArray[Any]:
    v, n = np.asarray(vector, float), np.asarray(plane.normal, float)
    result: NDArray[Any] = v - 2 * np.dot(v, n) * n
    return result


def project_point(plane: Plane, point: Any) -> NDArray[Any]:
    p, n = np.asarray(point, float), np.asarray(plane.normal, float)
    result: NDArray[Any] = p - np.dot(p - np.asarray(plane.point, float), n) * n
    return result


def reflect_row(plane: Plane, row: Any) -> NDArray[Any]:
    """The twin's control value: reflected displacement, reflected negated rotation, same scales."""
    values = np.array(row, float)
    values[0:3] = reflect_vector(plane, values[0:3])
    values[3:6] = -reflect_vector(plane, values[3:6])
    return values


def midline_row(plane: Plane, row: Any) -> NDArray[Any]:
    """A midline control's symmetric part: in-plane displacement, rotation about the normal."""
    values, n = np.array(row, float), np.asarray(plane.normal, float)
    values[0:3] -= np.dot(values[0:3], n) * n
    values[3:6] = np.dot(values[3:6], n) * n
    return values


def symmetrize(plane: Plane, twins: Any, before: Any, after: Any) -> NDArray[Any]:
    """Control values after an edit, with each changed control's twin written to match it. When
    both twins changed, the lower control id wins."""
    values = np.array(after, float)
    changed = np.flatnonzero(np.any(values != np.asarray(before, float), axis=1))
    written: set[int] = set()
    for control in changed:
        twin = int(twins[control])
        if twin == control:
            values[control] = midline_row(plane, values[control])
        elif control not in written:
            values[twin] = reflect_row(plane, values[control])
            written.add(twin)
    return values


def mirrored_rules(rules: Rules, twins: Any) -> Rules:
    """Rules whose restored, removed and merged nodes include every twin."""

    def closed(nodes: tuple[int, ...]) -> tuple[int, ...]:
        both = {int(node) for node in nodes} | {int(twins[node]) for node in nodes}
        return tuple(sorted(node for node in both if node >= 0))

    protect, suppress = closed(rules.protect), closed(rules.suppress)
    return replace(rules, protect=protect, suppress=suppress, collapse=closed(rules.collapse))


def mirrored_rest_move(
    graph: PreparedGraph,
    threshold: float,
    rules: Rules,
    plane: Plane,
    control_twins: Any,
    control: int,
    target: Any,
) -> Rules:
    """Rules with a control and its twin moved in the rest pose to target and its reflection; a
    midline control moves to target's projection onto the plane."""
    twin = int(control_twins[control])
    if twin == control:
        return graph.move_rest(threshold, rules, control, project_point(plane, target))
    moved = graph.move_rest(threshold, rules, control, target)
    return graph.move_rest(threshold, moved, twin, reflect_point(plane, target))
