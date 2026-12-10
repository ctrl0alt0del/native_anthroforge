"""Resolve a selected limb from its parent-child joint.

Until 0.5.2 a limb read its child's attachment face and the surface point it was bound to.
SCP surface attachment left in milestone 3 stage D part 3: a graph pair joins at two graph
controls, so the limb runs between their world origins and its automatic radius is the child's
cross-section at its joint control. A child that follows its parent's origin has no joint; its
limb runs between the two origins and needs an authored radius.
"""

from typing import Any

import numpy as np

from anthroforge.core.entities import IDENTITY
from anthroforge.core.joints import graph_pair
from anthroforge.core.mirroring import MirrorInstance
from anthroforge.core.results import geometry_asset

from . import attachment_ends, graph_hooks, joint_operations
from .graph_joints import transformed

BAND = 0.05  # Cross-section half-width, as a fraction of the child's extent along the lever.


def dimensions(engine: Any, document: Any, item: Any, assets: Any) -> float:
    """The child's largest radial distance in its cross-section at the joint control."""
    vertices, origin, lever = joint_section(engine, document, item, assets)
    along = (vertices - origin) @ lever
    near = np.abs(along) <= np.abs(along).min() + BAND * float(np.ptp(along))
    ring = vertices[near] - np.outer(along[near], lever)
    radius = float(np.linalg.norm(ring - ring.mean(axis=0), axis=1).max())
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError(f"{item.name}: the joint cross-section has no measurable radius.")
    return radius


def joint_section(engine: Any, document: Any, item: Any, assets: Any) -> tuple[Any, Any, Any]:
    """World vertices of the child, its joint control's origin and unit lever."""
    parent = document.index.entities.get(item.parent)
    if parent is None or item.joint is None or not graph_pair(item, parent):
        raise ValueError(f"{item.name}: automatic radius needs a graph joint; set the radius.")
    child = graph_hooks.hooked(engine, document, item, assets)
    frames, world = joint_operations.frames(engine, child, assets), joint_operations.world(item)
    index = frames.index(item.joint.child)
    vertices = transformed(world, assets[geometry_asset(item)].mesh.array(0))
    lever = world[:3, :3] @ frames.axes[index][:, 0]
    return vertices, transformed(world, frames.origins[index]), lever / np.linalg.norm(lever)


def anchors(request: Any, item: Any, instance: str) -> tuple[Any, Any, Any]:
    points = attachment_ends.ends(request, item)
    mirror = MirrorInstance(item.id, instance)
    reflection = request.document.mirrors.plane(mirror).frame if instance else IDENTITY
    matrix = np.asarray(reflection).reshape(4, 4)
    child, support = np.asarray(points).reshape(2, 3) @ matrix[:3, :3].T + matrix[:3, 3]
    return child, support, matrix[:3, :3]


def settings(request: Any, src: Any, declaration: Any, base: Any) -> dict[str, Any]:
    item = request.document.index.entities[src.owner]
    child, support, _ = anchors(request, item, src.instance)
    shape = declaration.limb
    radius = limb_radius(request, item, shape, base)
    result = dict(
        child_point=child.tolist(),
        parent_point=support.tolist(),
        boundary_radius=shape.boundary_radius or 0.75 * radius,
    )
    if base is None:
        rest = shape.rest_radius or radius
        return result | dict(rest_radius=rest, material_length_ratio=0.4 * rest / radius)
    return result | {key: base[key] for key in ("rest_radius", "material_length_ratio")}


def limb_radius(request: Any, item: Any, shape: Any, base: Any) -> float:
    if base and shape.boundary_radius is not None:
        return float(shape.boundary_radius)
    if item.joint is not None:
        return dimensions(request.engine, request.document, item, request.resources.meshes)
    if shape.boundary_radius is None or (base is None and shape.rest_radius is None):
        raise ValueError(f"{item.name}: automatic radius needs a graph joint; set the radius.")
    # An origin-following child has no joint section. Use the default aperture-to-radius ratio.
    return float(shape.boundary_radius) / 0.75
