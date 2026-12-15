"""Carry local outer-guide motion into the fixed Final mesh alongside skeletal deformation."""

import json
from typing import Any

import numpy as np

from anthroforge.core.entities import IDENTITY
from anthroforge.core.skin_pipeline import RepairRequired
from anthroforge.native import point_attachments, topology

from . import guide_material_transfer as transfer


def capture(doc: Any, resources: Any, topology_mesh: Any, outer: Any, cancel: int) -> Any:
    rows = doc.guiding_surface.layers
    key = rows[-1 if rows[0].prefix else 0].stage.asset
    base = resources.meshes[key].mesh
    if not np.array_equal(base.array(3), outer.array(3)):
        raise ValueError("The outer guide has no correspondence to the skeletal guide.")
    positions = topology_mesh.array(0)
    _, bindings = point_attachments.capture(outer.engine, [outer.handle], [IDENTITY], positions, cancel=cancel)
    arrays = dict(guide_corners=bindings[:, :3].astype(np.int32), guide_weights=bindings[:, 3:6],
                  guide_offsets=outer.array(0) - base.array(0))
    if rows[0].prefix:
        arrays.update(transfer.material(doc, resources))
    return arrays, key


def apply(doc: Any, resources: Any, reference: Any, proposed: Any, cancel: int) -> Any:
    key = json.loads(reference.metadata).get("skeletal_guide")
    if not key:
        return proposed
    old = resources.meshes[key].mesh
    if 'guide_origins' in reference.arrays:
        return transfer.apply(doc, resources, reference.arrays, old, proposed, cancel)
    return legacy(doc, resources, reference, old, proposed, cancel)


def legacy(doc, resources, reference, old, proposed, cancel):
    guide = doc.guiding_surface
    base, outer = (resources.meshes[s.asset].mesh for s in (guide.layers[0].stage, guide.layers[-1].stage))
    current = outer.array(0) - base.array(0)
    arrays = reference.arrays
    if not np.any(current) and not np.any(arrays["guide_offsets"]):
        return proposed
    if base is not old and not topology.same_topology(old, base, cancel):
        raise RepairRequired("reference", "The skeletal guide remeshed under the tissue support.")
    return displaced(proposed, old, base, arrays, current)


def displaced(proposed: Any, old: Any, base: Any, arrays: Any, current: Any) -> Any:
    ids, w = arrays["guide_corners"], arrays["guide_weights"]
    before = np.einsum("ij,ijk->ik", w, arrays["guide_offsets"][ids])
    after = np.einsum("ij,ijk->ik", w, current[ids])
    if base is not old and np.any(before):
        old_axes, new_axes = basis(old.array(0)[ids]), basis(base.array(0)[ids])
        local = np.einsum("ijk,ik->ij", old_axes, before)
        before = np.einsum("ijk,ij->ik", new_axes, local)
    return proposed + (after - before)


def basis(triangles: Any) -> Any:
    edge = triangles[:, 1] - triangles[:, 0]
    normal = np.cross(edge, triangles[:, 2] - triangles[:, 0])
    x, z = unit(edge), unit(normal)
    return np.stack((x, np.cross(z, x), z), axis=1)


def unit(vectors: Any) -> Any:
    lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
    if np.any(lengths <= np.finfo(float).tiny):
        raise RepairRequired("reference", "A skeletal guide material triangle collapsed.")
    return vectors / lengths
