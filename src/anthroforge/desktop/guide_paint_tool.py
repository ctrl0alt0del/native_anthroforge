"""Capture separate visible guide strokes; only an explicit stroke can join endpoints."""

import numpy as np

from anthroforge.core.entities import IDENTITY

from . import section_queries


class GuidePaintTool:
    def __init__(self, tool):
        self.tool = tool
        self.clear()

    def clear(self):
        self.segments, self.active, self.interior = [], None, []
        self.select_interior, self.last_pixel = False, None
        self.revision = self.tool.controller.session.document.guiding_surface.drawing.stage.revision
        self.receipt = {}

    def hit(self, ray):
        controller = self.tool.controller
        session = controller.session
        guide = session.document.guiding_surface.drawing.stage
        if guide.revision != self.revision or guide.asset not in session.assets:
            raise ValueError("The SCP guide changed. Start a new stroke on the current guide.")
        mesh = session.assets[guide.asset].mesh
        hit = session.engine.pick(mesh, IDENTITY, ray[:3], ray[3:6])
        if not hit:
            return []
        occluders = section_queries.pick_scene(controller, ray[:3], ray[3:6], controller.snap_ids,
                                                controller.snap_handles, controller.snap_matrices)
        if len(occluders) and min(r[1] for r in occluders) < hit[0] - 1e-7:
            return []
        return hit[4:7]

    def surface_interior(self, ray, press):
        from .construction_creation import guided_surface

        hit = self.hit(ray)
        self.tool.hover = hit
        if press and hit and guided_surface(self.tool.controller, hit):
            self.tool.cancel()

    def pointer(self, ray, press):
        hit = self.hit(ray)
        self.tool.hover = hit
        if self.select_interior:
            if press and hit:
                self.preview(hit)
            return
        if press:
            self.tool.painting, self.last_pixel, self.active = True, None, None
            self.invalidate()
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
            last = self.active.pop()
            previous = self.segments.pop()
            closed = self.endpoint(self.tool.hover)
            if self.active and np.linalg.norm(np.subtract(self.active[0], closed)) < self.radius():
                closed = self.active[0]
            previous.append(closed if self.active else last)
            if len(previous) >= 2:
                self.segments.append(previous)
        self.active, self.tool.painting = None, False
        self.redraw()

    def radius(self):
        session = self.tool.controller.session
        path = session.assets[session.document.guiding_surface.drawing.stage.asset].mesh.bounds
        return np.linalg.norm(np.subtract(path[3:], path[:3]))*0.006

    def redraw(self):
        self.tool.resetPreview.emit()
        for stroke in self.segments:
            self.tool.pointsAdded.emit([[], *stroke])
        self.tool.changed.emit()

    def invalidate(self):
        session = self.tool.controller.session
        if session.guide_paint.job:
            session.guide_paint.clear()
            self.tool.controller.notify()
        self.receipt = {}

    def preview(self, point):
        args = dict(segments=self.segments, interior=point, revision=self.revision)
        self.tool.controller.run("guide.paint.preview", args)
        self.interior, self.select_interior = point, False

    def synchronize(self):
        status = self.tool.controller.session.guide_paint.status()
        if status != self.receipt:
            self.receipt = status
            self.tool.changed.emit()

    def commit(self):
        args = dict(token=self.receipt.get("token", ""))
        result = self.tool.controller.run("guide.paint.commit", args)
        if result:
            self.tool.cancel()
            self.tool.controller.selection_view.select(result)
