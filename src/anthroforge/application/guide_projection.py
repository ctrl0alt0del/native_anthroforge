"""Batched projection onto triangulated guides."""

import numpy as np

from anthroforge.core.entities import IDENTITY
from anthroforge.native import point_attachments


def face_normals(faces):
    axes = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    lengths = np.linalg.norm(axes, axis=1)
    if np.any(lengths == 0):
        raise ValueError("A collapsed guide face has no clearance direction. Repair the guide.")
    return axes / lengths[:, None]


def project(mesh, points, cancel=0):
    flat = np.ascontiguousarray(points.reshape(-1, 3))
    args = mesh.engine, [mesh.handle], [IDENTITY], flat
    _, records = point_attachments.capture(*args, cancel=cancel)
    corners = records[:, :3].astype(int)
    faces = mesh.array(0)[corners]
    positions = np.einsum("ij,ijk->ik", records[:, 3:6], faces)
    normals = face_normals(faces)
    return positions.reshape(points.shape), normals.reshape(points.shape), corners
