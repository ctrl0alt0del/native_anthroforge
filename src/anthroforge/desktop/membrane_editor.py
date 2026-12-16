"""One captured gesture, one command. Selection decides which shared sheet is edited."""

import numpy as np

from anthroforge.application import guide_membranes, membrane_boundary, membrane_mcs
from anthroforge.core.membranes import DirectMembrane
from anthroforge.core.tissues import TissueVCP

from . import membrane_marks
from .values import qml


class Editor:
    def __init__(self, tool):
        self.tool = tool
        self.options = dict(radius_mm=40, single=False, spacing_mm=40, amount_mm=5, side="a")
        self.state, self.key = {}, None
        self.action = "Grab"
        self.focus = dict(root=-1, edge=-1)
        self.clear()

    def clear(self):
        self.stroke = []
        self.captured = None
        self.key = None

    @property
    def controller(self):
        return self.tool.controller

    def selection(self):
        objects = self.controller.session.document.registry.authored
        selected = objects.get(self.controller.selection)
        if isinstance(selected, TissueVCP):
            return objects.get(selected.source), selected.id
        return selected, ""

    def view_key(self, item, tissue, status):
        stage = self.controller.session.document.guiding_surface.drawing.stage
        review = status["token"], status["ready"], status["revision"], status["state"]
        return item, tissue, self.tool.mode, stage.asset, review, self.action, self.options.copy()

    def refresh(self):
        item, tissue = self.selection()
        if not tissue and self.action in ("Thickness", "Erase thickness"):
            self.action = "Grab"
        status = membrane_mcs.status(self.controller.session)
        key = self.view_key(item, tissue, status)
        if self.key == key:
            return
        self.key = key
        self.state = {}
        self.focus = dict(root=-1, edge=-1)
        if isinstance(item, DirectMembrane) and self.tool.mode in ("", "MEMBRANE_EDIT"):
            self.display(item, tissue, status if status["target"] == item.id else dict(graph=None))
        self.tool.changed.emit()

    def display(self, item, tissue, review):
        session = self.controller.session
        try:
            sheet = guide_membranes.current(session, item.id)
            info = guide_membranes.inspect(session, item.id, self.options["spacing_mm"])
            guide = session.assets[sheet.guide_interior.asset].mesh
            marks = self.marks(guide, sheet, info, review["graph"])
            if not self.tool.mode:
                marks["handles"] = []
            self.state = qml(dict(info, **marks, **self.options, target=item.id, tissue=tissue,
                                  action=self.action, review=review, broken=any(a.broken for a in sheet.arrows)))
        except (ValueError, KeyError) as error:
            self.state = dict(error=str(error))

    def marks(self, guide, sheet, info, graph):
        nodes = self.action in ("Move node", "Remove branch")
        graph = graph | self.focus if graph else None
        return membrane_marks.markers(guide, sheet, info["loops"], graph, nodes)

    def highlight(self, root, edge):
        self.focus = dict(root=root, edge=edge)
        status = self.state.get("review", {})
        if status.get("ready"):
            item, tissue = self.selection()
            self.display(item, tissue, status)
            self.tool.changed.emit()

    def pointer(self, ray, press):
        if self.state.get("review", {}).get("ready"):
            return
        self.track(ray, press)

    def configure(self, action, values):
        if not self.state.get("target"):
            return
        if action:
            self.action = action
        self.options.update(values)
        if self.tool.mode != "MEMBRANE_EDIT":
            if self.state["layer"] != self.controller.session.document.guiding_surface.active:
                self.controller.run("guide.checkpoint.select", dict(checkpoint=self.state["layer"]))
            self.tool.begin("MEMBRANE_EDIT")
        self.refresh()

    def track(self, ray, press):
        hit = self.tool.guide.hit(ray)
        self.tool.hover = hit
        if press and hit and "target" in self.state:
            self.captured = self.state
            self.tool.painting = True
            self.stroke = []
        if not self.tool.painting:
            return
        if not hit:
            self.cancel("Stroke left the visible guide. Try again.")
        elif not self.stroke or np.linalg.norm(np.subtract(hit, self.stroke[-1])) > .0001:
            self.stroke.append(hit)
            self.tool.pointsAdded.emit([hit])

    def cancel(self, message=""):
        self.tool.guide.message = message
        self.tool.painting = False
        self.tool.resetPreview.emit()
        self.clear()
        self.tool.changed.emit()

    def release(self):
        if not self.captured or not self.stroke:
            return
        data, stroke = self.captured, self.stroke
        self.cancel()
        try:
            command, args = gesture(data, stroke)
            self.controller.run(command, args)
        except (ValueError, IndexError) as error:
            self.cancel(str(error))
        self.refresh()


def nearest(rows, start):
    return min(rows, key=lambda row: np.linalg.norm(np.subtract(row[-1], start)))


def gesture(data, stroke):
    action = data["action"]
    base = dict(target=data["target"], generation=data["generation"])
    if action == "Thickness" or action == "Erase thickness":
        return "tissue.thickness", dict(target=data["tissue"], positions=stroke, side=data["side"],
                                        amount_mm=data["amount_mm"], radius_mm=data["radius_mm"],
                                        erase=action == "Erase thickness")
    if action in ("Arrow", "Move node", "Reverse", "Remove branch", "Delete arrow"):
        return "membrane.direction", dict(base, **direction(data, stroke))
    return "membrane.boundary", dict(base, **boundary(data, stroke))


def boundary(data, stroke):
    action, rows = data["action"].lower().replace(" ", "_"), data["loops"]
    handles = [(i, p["id"], p["position"]) for i, row in enumerate(rows) for p in row if p["handle"]]
    loop, point, _ = nearest(handles, stroke[0])
    args = dict(action=action, point=point, loop=loop, radius_mm=data["radius_mm"], single=data["single"])
    if action == "redraw":
        end = nearest([(p["id"], p["position"]) for p in rows[loop]], stroke[-1])[0]
        return dict(args, end=end, positions=stroke[1:-1])
    if action == "hole":
        return dict(args, positions=stroke, freehand=True)
    if action in ("add", "erase"):
        return dict(args, positions=stroke)
    return dict(args, position=stroke[-1])


def direction(data, stroke):
    action, arrows = data["action"], data["arrows"]
    if action == "Arrow":
        return draw(arrows, membrane_boundary.simplify(stroke, set(), .001), data["size"]*2)
    if not arrows:
        raise ValueError("Draw an arrow first.")
    nodes = [(a["id"], i, p) for a in arrows for i, p in enumerate(a["positions"])]
    arrow, node, _ = nearest(nodes, stroke[0])
    command = {"Move node": "move", "Reverse": "reverse", "Remove branch": "remove_branch", "Delete arrow": "delete"}
    return dict(action=command[action], arrow=arrow, node=node, positions=[stroke[-1]])


def draw(arrows, stroke, tolerance):
    if len(stroke) < 2:
        raise ValueError("Drag from a tail or shaft to the tip.")
    for arrow in arrows:
        for node, parent in enumerate(arrow["parents"][1:], 1):
            a, b = (np.asarray(arrow["positions"][i]) for i in (parent, node))
            t = np.clip((stroke[0]-a) @ (b-a) / max(1e-14, (b-a) @ (b-a)), 0, 1)
            point = a + t*(b-a)
            if np.linalg.norm(stroke[0]-point) < tolerance:
                return split(arrow["id"], parent, node, a, b, point, stroke, tolerance)
    return dict(action="draw", positions=stroke)


def split(key, parent, node, a, b, point, stroke, tolerance):
    if np.linalg.norm(a-point) < tolerance:
        return dict(action="branch", arrow=key, node=parent, positions=stroke[1:])
    if np.linalg.norm(b-point) < tolerance:
        return dict(action="branch", arrow=key, node=node, positions=stroke[1:])
    return dict(action="branch", arrow=key, node=node, shaft=True, positions=[point.tolist(), *stroke[1:]])
