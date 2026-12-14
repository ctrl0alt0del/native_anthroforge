"""Desktop gesture adapter. Completed strokes and accepted output stay in the session."""

import numpy as np

from anthroforge.application.muscle_paint import brush, strips
from anthroforge.application.muscle_paint.layout import offsets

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


def shape(part):
    raised = offsets(part, part.xyz, part.normals)
    center = part.xyz + raised[:, None] * part.normals
    ends = part.edges[[0, -1]]
    scale = np.ptp(part.width, axis=1)[:, None] / 4
    return dict(outline=np.vstack([part.edges[:, 0], part.edges[::-1, 1]]).tolist(),
                path=center.tolist(), tips=(center + part.flow * scale).tolist(),
                ends=ends.tolist(), base=part.xyz.tolist(), index=part.index)


def overlay(draft):
    try:
        return [shape(part) for part in strips.resolve(draft.strokes)], ""
    except ValueError as error:
        parts = []
        for i, stroke in enumerate(draft.strokes):
            if stroke.mode == "directional":
                parts.append(dict(path=[list(p) for p in stroke.points], index=i))
        return parts, str(error) if draft.strokes else ""


class MuscleTool:
    def __init__(self, tool):
        self.tool = tool
        self.options = dict(width=0.03, mode="directional", separate=False, clearance=0.001,
                            index=0, count=0, angle=10., tolerance=0.001)
        self.receipt, self.segments = {}, []
        self.shapes, self.correction, self.indices = [], "", []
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
        self.receipt = dict(state, options=self.options, shapes=self.shapes,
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
        self.shapes, self.correction = overlay(draft) if draft else ([], "")
        strokes = draft.strokes if draft else ()
        self.indices = [i for i, s in enumerate(strokes) if s.mode == "directional"]
        if self.options["index"] not in self.indices:
            self.options["index"] = self.indices[0] if self.indices else 0

    def action(self, op, args):
        self.tool.painting = False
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
        if row and np.linalg.norm(np.subtract(row[-1], hit)) < self.options["width"] / 20:
            return
        self.tool.pointsAdded.emit([hit] if row else [[], hit])
        row.append(hit)

    def release(self):
        if not self.tool.painting:
            return
        self.tool.painting = False
        segments = [row for row in self.segments if len(row) >= 2]
        if segments:
            keys = ("mode", "width", "separate", "clearance", "index")
            settings = {k: self.options[k] for k in keys}
            settings.update(segments=segments, view=self.camera, revision=self.tool.guide.revision)
            self.controller.run("muscle.paint.stroke", settings)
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
