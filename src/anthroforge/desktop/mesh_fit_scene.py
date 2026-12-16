"""Ephemeral renderer leases and viewport hit testing for session meshes."""

from dataclasses import replace

import igl
import numpy as np

from anthroforge.application.mesh_fit import checkpoint, intake, placement, review
from anthroforge.native import scene

from . import skin_scene


def markers(draft):
    return [dict(point=list(map(float, m.point)), kind=m.kind, radius=m.radius * 1000)
            for m in draft.marks]


def visible_points(guide, points, rays):
    """Test the eye-to-handle segment against the checkpoint before drawing or picking."""
    origins = np.array([r["origin"] for r in rays], dtype=float)
    directions = placement.unit(np.array([r["direction"] for r in rays], dtype=float))
    depths = np.sum((np.asarray(points) - origins) * directions, axis=1)
    hits = placement.intersections(guide.tree, guide, origins, directions)
    return [bool(depth > 0 and not any(0 < t < depth - 1.e-5 for _, t, *_ in row))
            for row, depth in zip(hits, depths, strict=True)]


def bounds(draft):
    mesh = placement.fitted(draft.rig, draft.pose) if draft.pose else draft.source.full
    center = (mesh.v.min(0) + mesh.v.max(0)) * .5
    return center.tolist(), float(np.ptp(mesh.v, axis=0).max())


def record(draft):
    return dict(id=draft.id, name=draft.name, kind="IMPORTED_MESH", owners=[], readonly=False,
                status="ready", is_construction=True, visible=draft.visible, transformable=False,
                transform_reason="Use the placement tools on the checkpoint.")


def ray_hit(surface, tree, origin, direction):
    origins = np.asarray(origin, float).reshape(1, 3)
    directions = placement.unit(np.asarray(direction, float).reshape(1, 3))
    hits, = placement.intersections(tree, surface, origins, directions)
    if hits:
        face, distance, _, _ = min(hits, key=lambda hit: hit[1])
        point = origins[0] + directions[0] * distance
        return dict(distance=distance, point=point.tolist(), face=face, triangle=face, vertex=-1)
    return None


class RenderSource:
    def __init__(self, session, draft):
        self.pose, self.source = draft.pose, draft.source
        self.surface = placement.fitted(draft.rig, draft.pose) if draft.pose else draft.source.full
        self.mesh = intake.triangles(session.engine, self.surface.v, self.surface.f)
        self.tree = igl.AABB()
        self.tree.init(self.surface.v, self.surface.f)

    def hit(self, origin, direction):
        return ray_hit(self.surface, self.tree, origin, direction)


def row(key, mesh, color, opacity=1.):
    result = dict(id=key, handle=mesh.handle, chunks=mesh.counts[4],
                  geometry_asset=str(mesh.handle),
                  geometry_revision=0, asset="", **skin_scene.placement(), **skin_scene.style())
    return result | dict(color=color, opacity=opacity)


def reflected(session, base, rule):
    frame = rule.frame
    return base | dict(id=base["id"] + "/" + rule.target, matrix=list(frame),
                       trs=session.engine.decompose(frame),
                       quaternion=scene.quaternion(session.engine, frame), color="#75ccdb")


def outlines(session, draft, mirrors):
    for i, part in enumerate(draft.result):
        if part.preview is None:
            continue
        chosen = i in draft.selected
        key = f"fit-outline:{draft.id}/{i}"
        base = row(key, part.preview.mesh, "#3dcba5" if chosen else "#889490", 1 if chosen else .4)
        yield base
        if chosen and draft.mirror:
            for plane in {p.frame: p for p in mirrors}.values():
                yield reflected(session, base, plane)


def effective_planes(session, draft):
    if not draft.mirror or not draft.selected:
        return ()
    preview = draft.result[draft.selected[0]].preview
    return review.planes(session.document, preview)


class Scene:
    def __init__(self, panel):
        self.panel = panel
        self.sources = {}
        self.meshes = []
        self.drag = None
        self.guide = self.key = None
        self.shown = {}

    def close(self):
        self.sources.clear()
        self.shown.clear()
        self.meshes.clear()
        self.guide = self.key = self.drag = None

    def support(self, draft):
        if self.key != draft.target:
            self.guide = checkpoint.surface(self.panel.session.resources, draft.target)
            self.key = draft.target
        return self.guide

    def position(self, draft, ray):
        guide = self.support(draft)
        hit = ray_hit(guide, guide.tree, ray["origin"], ray["direction"])
        if not hit:
            raise ValueError("Point at the checkpoint surface.")
        return hit["point"]

    def source(self, draft):
        item = self.sources.get(draft.id)
        if not item or item.pose is not draft.pose or item.source is not draft.source:
            item = RenderSource(self.panel.session, draft)
            self.sources[draft.id] = item
        return item

    def hits(self, origin, direction):
        return [dict(hit, id=key) for key, source in self.shown.items()
                if (hit := source.hit(origin, direction))]

    def rows(self):
        self.meshes, self.shown = [], {}
        drafts = self.panel.session.mesh_fit.drafts
        self.sources = {d.id: self.sources[d.id] for d in drafts if d.id in self.sources}
        if not drafts:
            self.key = self.guide = None
        for draft in drafts:
            if draft.visible:
                yield from self.display(draft)

    def display(self, draft):
        panel, session = self.panel, self.panel.session
        active = draft is panel.editing_draft
        if self.drag and self.drag[0] is draft:
            draft = replace(draft, pose=self.drag[1], result=())
        ready = active and checkpoint.current(session, draft)
        mode = panel.mode(draft) if ready and draft.result else "Mesh"
        if mode != "Membrane":
            source = self.shown[draft.id] = self.source(draft)
            self.meshes.append(source.mesh)
            opacity = .38 if mode == "Compare" else 1.
            yield row("fit-source:" + draft.id, source.mesh, "#df9965", opacity)
        if mode != "Mesh":
            self.meshes.extend(v.preview.mesh for v in draft.result if v.preview)
            yield from outlines(session, draft, panel.planes(draft))
