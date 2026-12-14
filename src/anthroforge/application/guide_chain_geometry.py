"""Chain stations in evaluated world space, shared by the editor and worker capture."""
from dataclasses import dataclass

import numpy as np

from anthroforge.core.results import geometry_asset
from anthroforge.native.scene import entity_frame

from . import attachment_ends


@dataclass(frozen=True)
class Bone:
    center: np.ndarray
    axis: np.ndarray
    length: float
    slender: bool
    low: np.ndarray
    high: np.ndarray
    vertices: np.ndarray

    def ends(self, parent):
        if parent is not None and (self.center - parent.center) @ self.axis < 0:
            return self.high, self.low
        return self.low, self.high


def measure(vertices):
    center = vertices.mean(axis=0)
    points = vertices - center
    _, axes = np.linalg.eigh(points.T @ points)
    projected = points @ axes
    spans = np.ptp(projected, axis=0)
    axis = axes[:, -1]
    low = center + axis * projected[:, -1].min()
    high = center + axis * projected[:, -1].max()
    return Bone(center, axis, spans[-1], spans[-1] > 2 * max(spans[:2]), low, high, vertices)


def outline(bone, basis):
    points = bone.vertices @ np.asarray(basis).T
    angles = np.arange(32) * np.pi / 16
    radii = np.vstack((np.cos(angles), np.sin(angles)))
    indices = (points @ radii).argmax(axis=0)
    return points[list(dict.fromkeys(indices))].tolist()


def evaluated(context, owner):
    item = context.document.entity(owner)
    asset = context.resources.meshes.get(geometry_asset(item))
    if not asset or not asset.mesh.counts[0]:
        return None
    frame = np.asarray(entity_frame(context.engine, item)).reshape(4, 4)
    return measure(asset.mesh.array(0) @ frame[:3, :3].T + frame[:3, 3])


def segment(context, key, bones):
    item = context.document.entity(key)
    bone = bones[key]
    start, end = bone.ends(bones.get(item.parent))
    if item.joint is not None and item.attachment.binding:
        joint = attachment_ends.ends(context, item)
        start = np.reshape(joint, (2, 3)).mean(axis=0)
        end = max((bone.low, bone.high), key=lambda p: np.linalg.norm(p - start))
    return start, end


def axis(segments, members):
    points = [segments[k][0] for k in members]
    points.append(segments[members[-1]][1])
    lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
    if not np.isfinite(lengths).all() or lengths.min() <= 0:
        raise ValueError("Invalid or coincident chain stations. Choose another base or tip.")
    return np.column_stack((points, np.r_[0, lengths.cumsum()] / lengths.sum()))


def plane(points, depth):
    index = 0 if depth is None else int(np.searchsorted(points[1:, 3], depth))
    a, b = points[index:index + 2]
    fraction = 1.0 if depth is None else (depth - a[3]) / (b[3] - a[3])
    normal = b[:3] - a[:3]
    cut = a[:3] + fraction * normal
    return index, cut, normal / np.linalg.norm(normal)


def projection(segments, paths):
    if not paths:
        return np.eye(3)[:2]
    tips = np.asarray([segments[p[-1]][1] for p in paths])
    axes = tips - np.asarray([segments[p[0]][0] for p in paths])
    along = np.mean(axes, axis=0)
    if not np.linalg.norm(along):
        along = next((a for a in axes if np.linalg.norm(a)), np.array([0, 1, 0]))
    along = along / np.linalg.norm(along)
    return np.array([across_axis(tips, along), -along])


def across_axis(tips, along):
    plane = np.eye(3) - np.outer(along, along)
    spread = (tips - tips.mean(axis=0)) @ plane
    if np.allclose(spread, 0):
        axis = plane[np.argmin(abs(along))]
        return axis / np.linalg.norm(axis)
    _, basis = np.linalg.eigh(spread.T @ spread)
    across = basis[:, -1]
    if across[np.argmax(abs(across))] < 0:
        across = -across
    return across
