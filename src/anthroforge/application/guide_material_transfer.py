"""Carry a local tissue edit through remeshing into fixed Final material samples."""
import hashlib
import json

import numpy as np

from anthroforge.core.skin_pipeline import RepairRequired
from anthroforge.native import guide_recovery

from . import guide_correspondence as correspondence


def fingerprint(values):
    encoded = json.dumps(values, separators=(",", ":")).encode()
    return np.frombuffer(hashlib.sha256(encoded).digest(), np.uint8)


def keys(origins):
    return np.ascontiguousarray(origins).view("V32").ravel()


def mapping(before, after):
    """Ambiguous seeds never establish material correspondence."""
    left, right = keys(before), keys(after)
    a, first, count = np.unique(left, return_index=True, return_counts=True)
    b, second, total = np.unique(right, return_index=True, return_counts=True)
    _, i, j = np.intersect1d(a, b, assume_unique=True, return_indices=True)
    valid = (count[i] == 1) & (total[j] == 1)
    result = np.full(len(left), -1, dtype=np.int64)
    result[first[i[valid]]] = second[j[valid]]
    return result


def affected(rows, resources, mesh, origins):
    mask = np.zeros(len(origins), dtype=bool)
    for parent, step in zip(rows, rows[1:], strict=False):
        if step.enclosure:
            continue
        moved = modified_vertices(parent, step, resources)
        seed = resources.skin[step.stage.data].arrays["vertex_origins"]
        mask |= np.isin(keys(origins), keys(seed[moved]))
    faces = mesh.array(3)
    mask[faces[mask[faces].any(axis=1)]] = True
    return mask


def modified_vertices(parent, step, resources):
    if step.fill:
        return resources.skin[step.stage.data].arrays['parent_vertices'] < 0
    old, new = (resources.meshes[r.stage.asset].mesh.array(0) for r in (parent, step))
    return np.linalg.norm(new - old, axis=1) > 1.e-10


def material(doc, resources):
    rows = doc.guiding_surface.layers
    stage = rows[-1].stage
    data = resources.skin[stage.data].arrays
    origins = data["vertex_origins"]
    mesh = resources.meshes[stage.asset].mesh
    return dict(guide_origins=origins, guide_owners=data["face_contributors"],
                guide_order=fingerprint([r.sources for r in rows if r.enclosure]),
                guide_edits=fingerprint([r.id for r in rows if not r.enclosure]),
                guide_active=affected(rows, resources, mesh, origins))


def exact(mesh, corners, owners, expected):
    lookup = {tuple(sorted(face)): i for i, face in enumerate(mesh.array(3).tolist())}
    matches = np.array([lookup.get(tuple(sorted(face)), -1) for face in corners.tolist()])
    return (matches >= 0) & (owners[matches] == expected).all(axis=1)


def recovered(mesh, triangle, position, owners, required, cancel):
    allowed = ((owners & required) == required).all(axis=1)
    normal, scale = correspondence.support(triangle)
    index, weights = guide_recovery.locate(mesh, allowed, position, normal, scale, cancel)
    face = mesh.array(3)[index]
    return weights @ mesh.array(0)[face], face


def influence(arrays, current, ids, new):
    old_area = arrays["guide_active"][ids].any(axis=1)
    added = current["guide_active"]
    shared = ((new >= 0) & added[new]).any(axis=1)
    if added.any() and not shared.any() and not old_area.any():
        raise RepairRequired("reference", "The edited tissue lost its terminal support.")
    return old_area | shared


def samples(old, mesh, arrays, current, cancel):
    ids, w = arrays["guide_corners"], arrays["guide_weights"]
    triangles = old.array(0)[ids]
    original = [correspondence.face_id(old, corners) for corners in ids]
    expected = arrays["guide_owners"][original]
    new = mapping(arrays["guide_origins"], current["guide_origins"])[ids]
    same = exact(mesh, new, current["guide_owners"], expected)
    before = np.einsum("ij,ijk->ik", w, triangles)
    after = np.einsum("ij,ijk->ik", w, mesh.array(0)[new])
    active = influence(arrays, current, ids, new)
    for i in np.flatnonzero(~same & active):
        after[i], new[i] = recovered(mesh, triangles[i], before[i], current["guide_owners"],
            expected[i], cancel)
    return np.where(active[:, None], after - before, 0.)


def apply(doc, resources, arrays, old, proposed, cancel):
    current = material(doc, resources)
    if np.array_equal(current["guide_edits"], arrays["guide_edits"]):
        return proposed
    if not np.array_equal(current["guide_order"], arrays["guide_order"]):
        raise RepairRequired("reference", "Physical contributors changed under the tissue support.")
    mesh = resources.meshes[doc.guiding_surface.layers[-1].stage.asset].mesh
    try:
        delta = samples(old, mesh, arrays, current, cancel)
    except (KeyError, ValueError) as error:
        raise RepairRequired("reference", "Cannot match tissue on the terminal guide.") from error
    return proposed + delta
