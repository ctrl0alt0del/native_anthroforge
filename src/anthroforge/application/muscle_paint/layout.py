"""Read and display legacy painting drafts without publishing construction objects."""

from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.spatial import cKDTree

from . import refinements
from .geometry import interpolate, length, stations
from .neighborhood import project
from .ribbon import normals as surface_normals


@dataclass
class Request:
    document: Any
    resources: Any
    draft: Any
    options: Any
    parts: list
    cancel: int
    steer: bool = False

    @property
    def mesh(self):
        return self.resources.meshes[self.draft.asset].mesh

    @property
    def previous(self):
        return self.document.object(self.draft.membrane) if self.draft.membrane else None


def offsets(part, xyz, normals, cancel=0):
    height = np.zeros(xyz.shape[:-1])
    for edit in part.height:
        distance, ids = cKDTree(edit.points).query(xyz)
        same = (normals * np.asarray(edit.normals)[ids]).sum(-1) > 0.5
        radius = np.min(np.asarray(edit.widths)[ids], axis=-1)
        same &= distance <= radius
        if edit.regions and same.any():
            same[same] = refinements.contains(edit.regions, xyz[same], cancel)
        weight = np.maximum(0, 1 - (2 * distance / edit.width)**2)**2
        height += same * weight * edit.clearance
    return height


def surface(mesh, part):
    normals = surface_normals(mesh, part)
    xyz = part.patch.points
    return xyz + offsets(part, xyz, normals)[:, None] * normals, normals


def target(request, part, fractions):
    xyz = part.sample(fractions)
    if part.boundary >= 0:
        main = request.parts[0].edges[:, part.boundary]
        values = np.interp(fractions, [0, 1], part.interval)
        roots = interpolate(stations(main), main, values)
        xyz[:, 0] = project(request.mesh, roots, request.cancel)[0]
    hits, normals, _ = project(request.mesh, xyz, request.cancel)
    if np.any(length(hits - xyz) > 1e-7):
        raise ValueError(f"Move the edge of stroke {part.index + 1} onto the drawing layer.")
    height = offsets(part, hits, normals, request.cancel)
    return hits, height, hits + height[..., None] * normals


def construct(request, layout):
    raise ValueError("Draw a Membrane directly on the guide.")
