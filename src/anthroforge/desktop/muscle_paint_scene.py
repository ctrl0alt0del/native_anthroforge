"""Transient depth-tested guides. Mesh ownership follows the current ribbon snapshot."""
from collections import defaultdict

import numpy as np
from scipy.spatial import cKDTree

from anthroforge.application.muscle_paint.geometry import length, unit
from anthroforge.application.muscle_paint.layout import offsets, surface

from . import skin_scene

STYLES = {"fill": ("#41dfcd", .42), "edge": ("#69ead8", 1.), "end": ("#ffd463", 1.),
          "path": ("#f1f8fc", 1.), "height": ("#f2b37b", 1.), "offset": ("#f2b37b", .58),
          "loop": ("#f2b37b", 1.)}


def tube(lines, radius):
    lines = lines[length(lines[:, 1] - lines[:, 0]) > 1e-11]
    axis = unit(lines[:, 1] - lines[:, 0])
    u = unit(np.cross(axis, np.eye(3)[np.abs(axis).argmin(1)]))
    v = np.cross(axis, u)
    circle = np.stack((u, v, -u, -v), axis=1) * radius
    points = lines[:, :, None, :] + circle[:, None]
    indices = np.arange(len(lines) * 8).reshape(-1, 2, 4)
    a, b = indices.transpose(1, 0, 2)
    c, d = np.roll(b, 1, 1), np.roll(a, 1, 1)
    return points.reshape(-1, 3), np.stack([a, d, c, a, c, b], -1).reshape(-1, 3)


def hints(part, radius):
    indices = np.linspace(0, len(part.xyz)-1, min(5, len(part.xyz)), dtype=int)
    base = part.xyz[indices]
    normals = part.normals[indices]
    height = offsets(part, base, normals)
    lifted = base + height[:, None] * normals
    if np.any(height):
        yield "height", tube(np.stack([base, lifted], axis=1), radius)
    width = np.ptp(part.width[indices], axis=1)
    side = part.side[indices]
    tip = lifted + part.flow[indices] * (width * .10)[:, None]
    wings = (width * .065)[:, None, None] * np.array([[1.], [-1.]])
    starts = lifted[:, None] + side[:, None] * wings
    segments = np.stack([starts, np.broadcast_to(tip[:, None], starts.shape)], axis=2)
    yield "path", tube(segments[1:-1].reshape(-1, 2, 3), radius)


def clearance(patch, raised, normals, radius):
    delta = raised - patch.points
    affected = (length(delta) > 1e-10)[patch.triangles].any(1)
    if affected.any():
        overlay = patch.points + normals * (radius * .4)
        yield "offset", (overlay, patch.triangles[affected])
        yield "offset", (raised, patch.triangles[affected])
    closest = cKDTree(patch.points).query(patch.center)[1]
    yield "path", tube(patch.center + delta[closest], radius)


def geometry(mesh, part):
    patch = part.patch
    radius = np.median(np.ptp(part.width, axis=1)) * .015
    raised, normals = surface(mesh, part)
    yield "fill", (patch.points + normals * (radius * .2), patch.triangles)
    yield "edge", tube(patch.outline, radius)
    yield "end", tube(patch.ends, radius * 1.65)
    if part.height:
        yield from clearance(patch, raised, normals, radius)
    else:
        yield "path", tube(patch.center, radius)
    yield from hints(part, radius)


def loop_ends(stroke, points):
    centers = points[[0, -1]]
    forward = centers - points[[1, -2]]
    normals = np.asarray(stroke.normals)[[0, -1]]
    side = unit(np.cross(normals, forward)) * stroke.width * .25
    return np.stack([centers - side, centers + side], axis=1)


def preview_geometry(guide, snapshot):
    for part in snapshot.parts:
        yield from geometry(guide, part)
    for stroke in snapshot.loops:
        points = np.asarray(stroke.points)
        segments = np.stack([points[:-1], points[1:]], axis=1)
        yield "loop", tube(segments, stroke.width * .03)
        yield "end", tube(loop_ends(stroke, points), stroke.width * .045)


def combine(engine, pieces):
    points, faces = zip(*pieces, strict=True)
    starts = np.cumsum([0, *map(len, points[:-1])])
    indices = np.vstack([f + offset for offset, f in zip(starts, faces, strict=True)])
    return engine.create_mesh(np.vstack(points), indices.ravel(), np.arange(0, indices.size + 1, 3))


def record(style, mesh):
    color, opacity = STYLES[style]
    name = "muscle-paint:" + style
    return skin_scene.placement() | skin_scene.style() | dict(
        id=name, handle=mesh.handle, chunks=mesh.counts[4], asset="",
        geometry_asset=f"{name}:{mesh.handle}", geometry_revision=0, color=color, opacity=opacity
    )


class Scene:
    def __init__(self):
        self.snapshot = None
        self.meshes = []
        self.records = []

    def rows(self, controller):
        tools = controller.drawing_tools
        if tools.mode != "MUSCLE_PAINT":
            return []
        service = controller.session.muscle_paint
        snapshot = service.display()
        if self.snapshot is not snapshot:
            self.rebuild(service, snapshot)
        return self.records

    def rebuild(self, service, snapshot):
        groups = defaultdict(list)
        if snapshot:
            guide = service.session.assets[service.current().asset].mesh
            for style, piece in preview_geometry(guide, snapshot):
                if len(piece[1]):
                    groups[style].append(piece)
        self.meshes = [combine(service.session.engine, batch) for batch in groups.values()]
        self.records = [record(k, m) for k, m in zip(groups, self.meshes, strict=True)]
        self.snapshot = snapshot
