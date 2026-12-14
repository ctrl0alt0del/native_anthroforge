"""Batched projection and material support for open Membrane lofts."""

import numpy as np
from scipy.spatial import cKDTree

from anthroforge.core.entities import IDENTITY
from anthroforge.native import point_attachments

from . import curve_sources, guide_correspondence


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


def witness(doc, resources, guide, use):
    path = resources.paths[doc.object(use.curve).result.asset]
    if path.capture is None or path.material is None:
        raise ValueError("Recapture the Membrane Fibers before building the next layer.")
    frame = np.asarray(curve_sources.use_frame(guide.engine, doc, use)).reshape(4, 4)
    actual = path.path.array()[:, :3] @ frame[:3, :3].T + frame[:3, 3]
    material = path.material @ frame[:3, :3].T + frame[:3, 3]
    triangles = guide.array(0)[path.capture.records[:, :3].astype(int)]
    return np.column_stack((actual, material, face_normals(triangles)))


def loft_material(doc, resources, source, guide, samples, cancel):
    rails = np.vstack([witness(doc, resources, guide, use) for use in source.curves])
    distance, nearest = cKDTree(rails[:, :3]).query(samples)
    trace = rails[nearest]
    # Remove local clearance before finding support, preserving the physical Tissue.
    reference = samples + trace[:, 3:6] - trace[:, :3]
    points, normals, corners = project(guide, reference, cancel)
    alignment = np.einsum("ij,ij->i", normals, trace[:, 6:])
    gap = np.linalg.norm(reference - points, axis=1)
    if np.any(alignment < 0.5) or np.any(gap > 0.5 * distance + 1e-7):
        raise ValueError(f"{source.name}: ambiguous guide support. Refine the Membrane rails.")
    faces = np.unique(corners, axis=0)
    return points, np.array([guide_correspondence.face_id(guide, f) for f in faces])
