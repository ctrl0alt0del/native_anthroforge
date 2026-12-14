"""A sparse texture in stroke coordinates, with samples attached to guide faces."""
from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter1d

from . import walk
from .geometry import frame, length, unit, visible
from .neighborhood import project


@dataclass(frozen=True)
class Sections:
    left: walk.Traces
    right: walk.Traces
    axes: np.ndarray

    def sheets(self, mesh):
        starts = np.r_[True, self.left.rows[1:] != self.left.rows[:-1]]
        return walk.atlas(mesh).sheets[self.left.faces[starts]]

    def sample(self, signed):
        left = self.left.sample(np.maximum(-signed, 0))
        right = self.right.sample(np.maximum(signed, 0))
        return np.where((signed < 0)[..., None], left, right)

    def support(self, mesh, widths, valid):
        sides = [covered_faces(side, width, valid)
                 for side, width in zip((self.left, self.right), widths.T, strict=True)]
        return mesh.array(3)[np.unique(np.concatenate(sides))]


def covered_faces(side, width, valid):
    begin = np.roll(side.distance, 1)
    begin[side.distance == 0] = 0
    use = valid[side.rows] & (begin <= width[side.rows] + 1e-11)
    return side.faces[use]


def longitudinal(points, limits):
    spacing = np.median(length(np.diff(points, axis=0)))
    sigma = np.clip(np.median(limits.sum(axis=1)) / max(spacing, 1e-10), 1, len(points))
    tangent = np.gradient(points, axis=0)
    flat = length(tangent) < 1e-12
    tangent[flat] = np.diff(points, axis=0, append=points[-1:])[flat]
    smooth = gaussian_filter1d(unit(tangent), sigma, axis=0, mode="nearest")
    reversed_path = walk.dots(smooth, tangent) <= 1e-12
    smooth[reversed_path] = tangent[reversed_path]
    return unit(smooth)


def transverse(mesh, points, side, limits, cancel):
    starts, normals, corners = project(mesh, points, cancel)
    axes = longitudinal(points, limits)
    sign = np.where(walk.dots(np.cross(normals, axes), side) < 0, -1, 1)
    axes = axes * sign[:, None]
    left = walk.trace(mesh, starts, corners, -axes, limits[:, 0], cancel)
    right = walk.trace(mesh, starts, corners, axes, limits[:, 1], cancel)
    return Sections(left, right, axes * sign[:, None])


def mask(mesh, sections, radius, view, cancel, preview):
    steps = 8 if preview else 64
    offsets = np.linspace(-radius, radius, steps*2 + 1)[:, None]
    samples = sections.sample(offsets)
    valid = visible(mesh, samples, view, cancel)
    left = np.logical_and.accumulate(valid[steps::-1], axis=0)
    right = np.logical_and.accumulate(valid[steps:], axis=0)
    widths = np.c_[left.sum(0), right.sum(0)] - 1
    reach = np.c_[sections.left.reach, sections.right.reach]
    extent = np.minimum(widths * (radius / steps), reach)
    return np.maximum(0, extent), valid[steps]


def footprint(mesh, points, normals, width, view, cancel, preview):
    _, side = frame(points, normals)
    limits = np.full((len(points), 2), width / 2)
    sections = transverse(mesh, points, side, limits, cancel)
    widths, valid = mask(mesh, sections, width / 2, view, cancel, preview)
    return widths, sections, valid & (widths.sum(1) > 1e-10)
