"""Capture separate visible guide strokes; only an explicit stroke can join endpoints."""

import numpy as np

from anthroforge.application import guide_paint
from anthroforge.core.entities import IDENTITY
from anthroforge.core.jobs import TERMINAL

from . import section_queries


class GuidePaintTool:
    def __init__(self, tool):
        self.tool = tool
        self.clear()

    def clear(self):
        self.segments, self.active, self.interior = [], None, []
        self.pending_point = None
        self.select_interior, self.last_pixel = False, None
        stage = self.tool.controller.session.document.guiding_surface.drawing.stage
        self.revision, self.asset = stage.revision, stage.asset
        self.receipt = {}
        self.boundary_ready, self.message = False, ""

    def is_current(self):
        session = self.tool.controller.session
        guide = session.document.guiding_surface.drawing.stage
        matching = (guide.revision, guide.asset) == (self.revision, self.asset)
        return matching and self.asset in session.assets

    def pick_interior(self):
        if self.boundary_ready and not (self.preview_pending or self.receipt.get("ready")):
            self.select_interior, self.message = True, ""

    @property
    def preview_pending(self):
        return bool(self.receipt.get("token") and self.receipt.get("state") not in TERMINAL)

    def hit(self, ray):
        controller = self.tool.controller
        session = controller.session
        guide = session.document.guiding_surface.drawing.stage
        if not self.is_current():
            raise ValueError("The SCP guide changed. Start a new stroke on the current guide.")
        mesh = session.assets[guide.asset].mesh
        hit = session.engine.pick(mesh, IDENTITY, ray[:3], ray[3:6])
        if not hit:
            return []
        return [] if self.blocked(ray, hit[0]) else hit[4:7]

    def blocked(self, ray, depth):
        controller = self.tool.controller
        occluders = section_queries.pick_scene(controller, ray[:3], ray[3:6], controller.snap_ids,
                                                controller.snap_handles, controller.snap_matrices)
        target = self.tool.membrane.state.get("target") if self.tool.mode == "MEMBRANE_EDIT" else None
        objects = controller.session.document.registry.authored
        for index, distance, *_ in occluders:
            owner = objects.get(controller.snap_ids[int(index)])
            if target and getattr(owner, "source", "") == target:
                continue
            if distance < depth - 1e-7:
                return True
        return False

    def place(self):
        point = self.active[0]
        self.segments.pop()
        last = self.pending_point
        if last is None and self.segments and not self.closed():
            last = self.segments[-1][-1]
        if last is not None and not np.array_equal(last, point):
            self.segments.append([last, point])
        self.pending_point = None if self.closed() else point

    def closed(self):
        self.check_boundary()
        return self.boundary_ready

    def pointer(self, ray, press):
        hit = self.hit(ray)
        self.tool.hover = hit
        if self.select_interior:
            if press and hit:
                self.preview(hit)
            elif press:
                self.message = "Click a visible part of the drawing layer inside the boundary."
            return
        if press:
            self.tool.painting, self.last_pixel, self.active = True, None, None
            self.invalidate()
            self.boundary_ready, self.message = False, ""
        if self.tool.painting:
            self.sample(hit, ray[6:8])

    def sample(self, hit, pixel):
        if not hit:
            self.active, self.last_pixel = None, None
            return
        if self.last_pixel is not None and np.linalg.norm(np.subtract(self.last_pixel, pixel)) < 5:
            return
        if self.active is None:
            self.active = [self.endpoint(hit)]
            self.segments.append(self.active)
            self.tool.pointsAdded.emit([[], self.active[0]])
        else:
            self.active.append(hit)
            self.tool.pointsAdded.emit([hit])
        self.last_pixel = pixel

    def endpoint(self, hit):
        session = self.tool.controller.session
        mesh = session.assets[session.document.guiding_surface.drawing.stage.asset].mesh
        extent = np.linalg.norm(np.subtract(mesh.bounds[3:], mesh.bounds[:3]))
        ends = [p for stroke in self.segments for p in (stroke[0], stroke[-1])]
        best = min(ends, key=lambda p: np.linalg.norm(np.subtract(p, hit)), default=hit)
        return best if np.linalg.norm(np.subtract(best, hit)) < extent*0.006 else hit

    def release(self):
        if self.active is not None and self.tool.hover:
            if len(self.active) == 1:
                self.place()
            else:
                self.finish_segment()
                self.pending_point = None
        self.segments = [stroke for stroke in self.segments if len(stroke) > 1]
        self.active, self.tool.painting = None, False
        self.check_boundary()
        self.redraw()

    def finish_segment(self):
        stroke = self.segments.pop()
        previous = stroke.pop()
        end = self.endpoint(self.tool.hover)
        if stroke and np.linalg.norm(np.subtract(stroke[0], end)) < self.radius():
            end = stroke[0]
        stroke.append(end if stroke else previous)
        if self.pending_point is not None and np.linalg.norm(np.subtract(stroke[0], self.pending_point)) < self.radius():
            stroke[0] = self.pending_point
        self.segments.append(stroke)

    def check_boundary(self):
        try:
            guide_paint.loops(self.segments)
        except ValueError:
            self.boundary_ready = False
        else:
            self.boundary_ready = True

    def radius(self):
        session = self.tool.controller.session
        path = session.assets[session.document.guiding_surface.drawing.stage.asset].mesh.bounds
        return np.linalg.norm(np.subtract(path[3:], path[:3]))*0.006

    def redraw(self):
        self.tool.resetPreview.emit()
        if self.pending_point is not None:
            self.tool.pointsAdded.emit([[], self.pending_point])
        for stroke in self.segments:
            self.tool.pointsAdded.emit([[], *stroke])
        self.tool.changed.emit()

    def invalidate(self):
        session = self.tool.controller.session
        self.receipt = {}
        if session.guide_paint.job:
            session.guide_paint.clear()
            self.tool.controller.notify()

    def preview(self, point):
        args = dict(segments=self.segments, interior=point, revision=self.revision)
        if self.tool.controller.run("guide.paint.preview", args):
            self.interior, self.select_interior, self.message = point, False, ""
            self.synchronize()
        else:
            self.message = self.tool.controller.message

    def synchronize(self):
        status = self.tool.controller.session.guide_paint.status()
        if status != self.receipt:
            self.receipt = status
            self.tool.changed.emit()

    def commit(self):
        if not self.receipt.get("ready"):
            return False
        args = dict(token=self.receipt.get("token", ""), membrane_only=True, name="Membrane")
        result = self.tool.controller.run("guide.paint.commit", args)
        if result:
            self.tool.cancel()
            self.tool.controller.selection_view.select(result)
        return bool(result)
