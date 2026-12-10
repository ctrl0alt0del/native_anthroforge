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


def followed(guide: Any, reference: Any, current: Any, parts: Any, allowed: Any) -> Any:
    """guide: captured guide points; reference/current: bone points at capture and now; parts: one
    slice per source; allowed: (points, sources) mask of each point's captured contributors."""
    from scipy.spatial import cKDTree  # Loaded on first use: the headless server must start lean.

    trees = [cKDTree(reference[part]) for part in parts]
    distances = np.stack([tree.query(guide)[0] for tree in trees], 1)
    owner = np.where(allowed, distances, np.inf).min(1, keepdims=True)
    near = allowed | (distances < owner)  # Captured bones, and any bone at least as close.
    near &= distances - np.where(near, distances, np.inf).min(1, keepdims=True) < 3 * BLEND
    moved = np.zeros((*distances.shape, 3))
    for b, (part, tree) in enumerate(zip(parts, trees, strict=True)):
        rows = np.flatnonzero(near[:, b])
        if len(rows):
            moved[rows, b] = fitted(guide[rows], reference[part], current[part], tree)
    return blended(np.where(near, distances, np.inf), moved)


def contributors(arrays: Any, points: int, sources: int) -> Any:
    """Which sources each guide point was captured to; every source where nothing is recorded."""
    if "targets" not in arrays:
        return np.ones((points, sources), bool)
    allowed = np.zeros((points, sources), bool)
    allowed[np.asarray(arrays["point_ids"]), np.asarray(arrays["targets"])] = True
    allowed[~allowed.any(1)] = True  # A point without a record may follow any bone.
    return allowed


def fitted(guide: Any, reference: Any, current: Any, tree: Any) -> Any:
    near = tree.query(guide, k=min(NEIGHBOURS, len(reference)))[1].reshape(len(guide), -1)
    return affine(guide, reference, current, near)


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


def blended(distances: Any, moved: Any) -> Any:
    excess = distances - distances.min(1, keepdims=True)
    weights = np.exp(-((excess / BLEND) ** 2))
    weights /= weights.sum(1, keepdims=True)
    return np.einsum("vb,vbi->vi", weights, moved)
