"""Predict the guide by letting each point follow the local motion of the bone surface it wraps.

Every captured guide point fits an affine map to the capture-to-current motion of its nearest bone
points, so it turns and scales with the bone like the graph skinning that moved the bone. Points
between bones blend the bones by surface distance. The Kinetic Facade corrects the result.
"""

from typing import Any

import numpy as np

NEIGHBOURS = 16  # Bone points per affine fit.
BLEND = 0.003  # Metres: how far past the nearest bone another bone still takes part.
RIDGE = 1e-2  # Pulls a poorly spread fit toward a pure translation.


def followed(guide, reference, current, parts, allowed, plans=None):
    """Use captured raw bone slices and contributor masks in the guide frame."""
    from .guide_follow_plans import Plans

    return (plans or Plans(0)).predict(guide, reference, current, parts, allowed)


def contributors(arrays: Any, points: int, sources: int) -> Any:
    """Which sources each guide point was captured to; every source where nothing is recorded."""
    if "targets" not in arrays:
        return np.ones((points, sources), bool)
    allowed = np.zeros((points, sources), bool)
    allowed[np.asarray(arrays["point_ids"]), np.asarray(arrays["targets"])] = True
    allowed[~allowed.any(1)] = True  # A point without a record may follow any bone.
    return allowed


def affine(guide: Any, reference: Any, current: Any, near: Any) -> Any:
    source, target = reference[near], current[near]
    source_centre, target_centre = source.mean(1), target.mean(1)
    x, y = source - source_centre[:, None], target - target_centre[:, None]
    gram, cross = np.einsum("vki,vkj->vij", x, x), np.einsum("vki,vkj->vij", x, y)
    ridge = RIDGE * np.trace(gram, axis1=1, axis2=2)[:, None, None] / 3 + 1e-18
    linear = np.linalg.solve(gram + ridge * np.eye(3), cross + ridge * similarity(x, y, cross))
    return target_centre + np.einsum("vi,vij->vj", guide - source_centre, linear)


def similarity(x: Any, y: Any, cross: Any) -> Any:
    """Best rotation with uniform scale per patch (row-vector convention): the fit's fallback where
    the patch cannot see a direction, such as across a flat piece of bone."""
    u, _, vt = np.linalg.svd(cross)
    flip = np.sign(np.linalg.det(u @ vt))
    u[:, :, 2] *= flip[:, None]
    scale = np.sqrt((y**2).sum((1, 2)) / np.maximum((x**2).sum((1, 2)), 1e-30))
    return scale[:, None, None] * (u @ vt)
