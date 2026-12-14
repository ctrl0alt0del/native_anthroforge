"""Desktop gesture adapter. Completed strokes and accepted output stay in the session."""

import numpy as np

from anthroforge.application.muscle_paint import brush
from anthroforge.application.muscle_paint.service import inputs

from . import muscle_paint_scene

MODE_NAMES = {
    "directional": "Directional",
    "add": "Add perimeter",
    "erase": "Erase perimeter",
    "clearance": "Fiber clearance",
    "redraw": "Redraw direction",
    "start": "Move start",
    "end": "Move end",
}


def view(controller, ray):
    tool = controller.drawing_tools
    camera = tool.branch.camera or ray[:3]
    leases = controller.render_model.leases
    pairs = zip(controller.snap_handles, controller.snap_matrices, strict=True)
    obstacles = [(leases[int(h)], m) for h, m in pairs]
    return dict(eye=camera, direction=ray[3:6], perspective=tool.branch.perspective,
                occluders=obstacles)


class MuscleTool:
    def __init__(self, tool):
        self.tool = tool
        self.options = dict(width=0.03, mode="directional", separate=False, clearance=0.001,
                            index=0, count=0, angle=10., tolerance=0.001)
        self.receipt, self.segments = {}, []
        self.scene = muscle_paint_scene.Scene()
        self.correction, self.indices = "", []
        self.previous, self.fit_job = None, ""

    @property
    def controller(self):
        return self.tool.controller

    @property
    def service(self):
        return self.controller.session.muscle_paint

    def enter(self):
        selected = self.controller.selection
        if selected and any(p.membrane == selected for p in self.service.drafts):
            self.service.select(membrane=selected)
        if not self.service.active:
            self.service.new(f"Muscle {len(self.service.drafts) + 1}")
        self.tool.context = self.tool.signature()
        self.tool.guide.clear()
        self.synchronize()

    def synchronize(self):
        service, old = self.service, self.receipt
        draft = service.current() if service.active else None
        state = service.status()
        state["findings"] = [dict(r, position=list(r["position"])) for r in state["findings"]]
        if self.previous is not draft:
            self.refresh(draft)
        self.receipt = dict(state, options=self.options,
                            modes=list(brush.MODES), labels=MODE_NAMES,
                            correction=self.correction, strokes=self.indices,
                            name=draft.name if draft else "")
        if self.receipt != old:
            self.tool.changed.emit()
        self.select_result(state)

    def select_result(self, state):
        if state["job"] and state["job"] == self.fit_job and state["state"] == "succeeded":
            self.fit_job = ""
            self.controller.selection_view.select(state["membrane"])

    def refresh(self, draft):
        self.previous = draft
        self.correction = draft.ribbon.correction if draft and draft.ribbon else ""
        strokes = draft.strokes if draft else ()
        self.indices = [i for i, s in enumerate(strokes) if s.mode == "directional"]
        if self.options["index"] not in self.indices:
            self.options["index"] = self.indices[0] if self.indices else 0

    def action(self, op, args):
        self.tool.painting = False
        self.service.preview.clear()
        self.tool.resetPreview.emit()
        if op == "setting":
            self.options = dict(self.options, **args)
        elif op == "tissue":
            self.tissue()
        else:
            self.controller.run("muscle.paint." + op, args)
        if self.tool.mode == "MUSCLE_PAINT":
            self.synchronize()

    def tissue(self):
        draft = self.service.current()
        key = self.controller.run("tissue.create", dict(source=draft.membrane, name=draft.name))
        if key:
            self.tool.cancel()
            self.controller.selection_view.select(key)

    def pointer(self, ray, press):
        if not self.service.active:
            return
        hit = self.tool.guide.hit(ray)
        self.tool.hover = hit
        if self.service.pending():
            return
        if press:
            self.service.preview.start()
            self.tool.painting = True
            self.segments = []
            self.camera = view(self.controller, ray)
        if self.tool.painting:
            self.sample(hit)

    def sample(self, hit):
        if not hit:
            if self.segments and self.segments[-1]:
                self.segments.append([])
            return
        if not self.segments:
            self.segments.append([])
        row = self.segments[-1]
        if row and np.linalg.norm(np.subtract(row[-1], hit)) < 1e-10:
            return
        row.append(hit)
        if len(row) >= 2:
            self.service.preview.request(inputs(self.service.session, **self.settings()))

    def settings(self):
        keys = ("mode", "width", "separate", "clearance", "index")
        segments = [row for row in self.segments if len(row) >= 2]
        values = {k: self.options[k] for k in keys}
        return dict(values, segments=segments, view=self.camera)

    def pump(self):
        from . import scene_projection

        if self.tool.mode != "MUSCLE_PAINT":
            return
        self.service.preview.pump()
        if self.tool.painting and self.service.preview.state is None:
            self.tool.painting = False
        if self.service.display() is not self.scene.snapshot:
            scene_projection.publish(self.controller)
        if self.service.pending() != self.receipt.get("pending"):
            self.synchronize()

    def release(self):
        if not self.tool.painting:
            return
        self.tool.painting = False
        values = self.settings()
        if values["segments"] and self.service.preview.state is not None:
            values["revision"] = self.tool.guide.revision
            self.controller.run("muscle.paint.stroke", values)
        if not self.service.pending():
            self.service.preview.clear()
        self.tool.resetPreview.emit()
        self.synchronize()

    def finish(self):
        if self.service.pending():
            return self.action("cancel", {})
        options = dict(tolerance=self.options["tolerance"], angle=self.options["angle"])
        if self.options["count"]:
            options["count"] = self.options["count"]
        name = "update" if self.service.current().membrane else "generate"
        self.fit_job = self.controller.run("muscle.paint." + name, options)
        self.synchronize()
