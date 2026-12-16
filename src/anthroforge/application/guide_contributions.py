"""Read material from the stage that generated the tissue and its physical instance."""

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from anthroforge.core.entities import IDENTITY
from anthroforge.native import paths, tissue_domain, tissue_inflation, triangle_material

from . import guide_correspondence, guide_tissue_boundary, skin_capture


@dataclass
class Contribution:
    owner: str
    key: str
    signature: str
    mesh: Any
    base: Any
    faces: Any
    mirror_meshes: dict = field(default_factory=dict)
    mirror_base: Any = None
    mirror_captures: dict = field(default_factory=dict)


def transform(frame: Any, positions: Any) -> Any:
    matrix = np.asarray(frame).reshape(4, 4)
    return positions @ matrix[:3, :3].T + matrix[:3, 3]


def point_source(doc: Any, resources: Any, source: Any, item: Any, guide: Any) -> tuple[Any, Any]:
    hit = guide_correspondence.resolve(doc.guiding_surface.layer(source.guide.layer).stage, resources, source.guide)
    face = [guide_correspondence.face_id(guide, hit.corners)]
    center = np.asarray(item.base_state.frame).reshape(4, 4)[:3, 3]
    return center[None, :], face


def curve_source(doc: Any, resources: Any, source: Any, item: Any, guide: Any) -> tuple[Any, Any]:
    asset = resources.paths[item.base_result.asset]
    samples = paths.sample(asset.path, item.resolution, 0, 1, item.base_state.frame)
    return samples[:, :3], np.unique(asset.guide_faces)


def surface_source(doc: Any, resources: Any, source: Any, item: Any, guide: Any) -> tuple[Any, Any]:
    base = resources.meshes[item.base_result.asset].mesh
    if not source.guide_interior:
        # The loft interior is mapped after Final material samples have been resolved.
        return base.array(0), None
    origins, weights = triangle_material.arrays(base)
    if len(origins) < 2 or origins[0] != guide.counts[3]:
        raise ValueError(f"{item.name}: missing guide face correspondence on tissue Base.")
    if hasattr(source, "loops"):
        return contacts(base, guide, origins[1:], weights), np.unique(origins[1:])
    return base.array(0), np.unique(origins[1:])


def contacts(base, guide, parents, weights):
    corners = guide.array(0)[guide.array(3)[parents]]
    xyz = np.empty_like(base.array(0))
    xyz[base.array(3)] = weights.reshape(-1, 3, 3) @ corners
    return xyz


ADAPTERS = dict(POINT=point_source, CURVE=curve_source, SURFACE=surface_source)


def empty_material_cut(item: Any, resources: Any) -> bool:
    """Older projects can contain an accepted, fully trimmed anatomical muscle."""
    result, material = item.final_result, item.final_material
    if result.status != "ready" or result.error or not material or not material.crop.enabled:
        return False
    asset = resources.meshes.get(result.asset)
    return asset is not None and asset.mesh.counts[3] == 0


def for_layer(engine: Any, doc: Any, resources: Any, layer: Any, cancel: int) -> list[Any]:
    from . import guide_layers

    guide = resources.meshes[layer.stage.asset].mesh
    return [
        capture(engine, doc, resources, source, guide, cancel)
        for source in guide_layers.tissues(doc, layer.id)
        if not empty_material_cut(doc.object(source.owner), resources)
    ]


def capture(engine: Any, doc: Any, resources: Any, identity: Any, guide: Any, cancel: int) -> Contribution:
    if identity.instance:
        from . import vcp_mirror

        return vcp_mirror.capture(engine, doc, resources, identity, guide, cancel)
    return original(engine, doc, resources, identity, guide, cancel)


def original(engine: Any, doc: Any, resources: Any, identity: Any, guide: Any, cancel: int) -> Contribution:
    item = doc.object(identity.owner)
    row = skin_capture.surface(engine, doc, resources, identity)
    points, faces = material_samples(doc, resources, item, guide, row, cancel)
    mesh = tissue_inflation.source(row.mesh, row.frame, cancel)
    if item.base_state.kind == "SURFACE":
        mesh, points = guide_tissue_boundary.physical(mesh, points)
    key = identity.owner + "/" + identity.instance
    signature = repr((row.asset, row.frame, item.base_result, item.base_state))
    return Contribution(identity.owner, key, signature, mesh, points, faces)


def material_samples(doc: Any, resources: Any, item: Any, guide: Any, row: Any, cancel: int) -> Any:
    if not item.final_material or item.final_material.base != item.base_result.asset:
        raise ValueError(f"{item.name}: waiting for matching Base and Final material.")
    source = doc.object(item.source)
    base, faces = ADAPTERS[item.base_state.kind](doc, resources, source, item, guide)
    samples = tissue_domain.base_samples(row.mesh, base, cancel)
    if samples is None:
        raise ValueError(f"{item.name}: Final tissue lost its base material correspondence.")
    points = transform(row.frame, samples)
    if item.base_state.kind == "SURFACE" and not source.guide_interior:
        from .guide_loft_support import loft_material
        grid = transform(row.frame, base)
        return loft_material(doc, resources, source, guide, points, cancel, grid)
    return points, faces


def physical_faces(guide: Any, points: Any, faces: Any, instance: str, cancel: int) -> Any:
    if not instance:
        return faces
    from anthroforge.native import point_attachments

    _, rows = point_attachments.capture(guide.engine, [guide.handle], [IDENTITY], points, cancel=cancel)
    ids, weights = rows[:, :3].astype(int), rows[:, 3:6]
    snapped = np.einsum("ij,ijk->ik", weights, guide.array(0)[ids])
    distances = np.linalg.norm(points - snapped, axis=1)
    extent = np.linalg.norm(np.subtract(guide.bounds[3:], guide.bounds[:3]))
    if distances.max(initial=0) > max(extent * 1e-7, 1e-12):
        raise ValueError(f"Mirrored VCP {instance} leaves the SCP guide. Repair the mirrored support.")
    return np.unique([guide_correspondence.face_id(guide, row) for row in ids])
