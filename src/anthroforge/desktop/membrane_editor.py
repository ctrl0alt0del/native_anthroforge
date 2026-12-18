"""One captured gesture, one command. Selection decides which shared sheet is edited."""

import numpy as np

from anthroforge.application import guide_membranes, membrane_boundary, membrane_mcs, membrane_pins
from anthroforge.core.membranes import DirectMembrane
from anthroforge.core.tissues import TissueVCP

from . import membrane_marks
from .values import qml

PIN_TOOLS = ("Add pin", "Move pin", "Remove pin")


class Editor:
    def __init__(self, tool):
        self.tool = tool
        self.options = dict(radius_mm=40, single=False, spacing_mm=40, amount_mm=5, side="a")
        self.state, self.key = {}, None
        self.action = "Grab"
        self.proposal_key = None
        self.focus = dict(root=-1, edge=-1)
        self.clear()

    def clear(self):
        self.stroke = []
        self.captured = None
        self.key = None
        self.conflict = ()

    @property
    def controller(self):
        return self.tool.controller

    def selection(self, status):
        objects = self.controller.session.document.registry.authored
        selected = objects.get(self.controller.selection)
        if self.tool.mode == "MEMBRANE_EDIT" and status["token"]:
            return objects.get(status["target"]), ""
        if isinstance(selected, TissueVCP):
            return objects.get(selected.source), selected.id
        return selected, ""

    def view_key(self, item, tissue, status):
        stage = self.controller.session.document.guiding_surface.drawing.stage
        revision = status["token"], status["revision"], status["ready"]
        if self.proposal_key != revision:
            self.proposal_key = revision
            self.focus = dict(root=-1, edge=-1)
        return (item, tissue, self.tool.mode, stage.asset, revision, status["state"], self.action,
                self.options.copy(), self.controller.selection, self.side_pins(tissue))

    def side_pins(self, tissue):
        if not tissue or self.action not in PIN_TOOLS:
            return ()
        item = self.controller.session.document.object(tissue)
        return getattr(item.parts[0], self.options["side"]).pins

    def sync_target(self, tissue):
        if not tissue and self.action in ("Thickness", "Erase thickness", *PIN_TOOLS):
            self.action = "Grab"
        if not tissue or not self.controller.session.document.object(tissue).both_sides:
            self.options["side"] = "a"

    def refresh(self):
        status = membrane_mcs.status(self.controller.session)
        item, tissue = self.selection(status)
        self.sync_target(tissue)
        key = self.view_key(item, tissue, status)
        if self.key == key:
            return
        if self.key is not None and self.key[0] != item:
            self.conflict = ()
        self.key = key
        self.state = {}
        if isinstance(item, DirectMembrane) and self.tool.mode in ("", "MEMBRANE_EDIT"):
            self.display(item, tissue, status if status["target"] == item.id else dict(graph=None))
        self.tool.changed.emit()

    def display(self, item, tissue, review):
        session = self.controller.session
        try:
            sheet = guide_membranes.current(session, item.id)
            info = guide_membranes.inspect(session, item.id, self.options["spacing_mm"])
            guide = session.assets[sheet.guide_interior.asset].mesh
            review = self.proposal(review, item)
            marks = self.markings(guide, sheet, info, review["graph"], tissue)
            self.state = qml(dict(info, **marks, **self.options, target=item.id, tissue=tissue,
                                  action=self.action, review=review,
                                  broken=any(a.broken for a in sheet.arrows)))
        except (ValueError, KeyError) as error:
            self.state = dict(error=str(error))

    def markings(self, guide, sheet, info, graph, tissue):
        rows = info["loops"]
        self.targets, marks = membrane_marks.markers(guide, sheet, rows, graph, self.action)
        if self.conflict and self.tool.mode:
            marks["tiles"].extend(membrane_marks.warning(guide, self.conflict, self.targets))
        if not self.tool.mode:
            marks["handles"] = []
        elif self.side_pins(tissue):
            session = self.controller.session
            item = session.document.object(tissue)
            pins = membrane_pins.positions(session, item, self.options["side"])
            membrane_marks.pin_handles(guide, self.targets, marks, pins)
        return marks

    def proposal(self, review, item):
        if not review.get("token"):
            return review
        result = dict(review, name=item.name, away=self.controller.selection != item.id)
        if review["graph"]:
            tips = review["graph"]["terminals"]
            if self.focus["root"] not in tips:
                self.focus["root"] = next(iter(tips), -1)
            result["graph"] = review["graph"] | self.focus
        return result

    def highlight(self, root, edge):
        status = membrane_mcs.status(self.controller.session)
        if status["ready"]:
            self.focus = dict(root=root, edge=edge)
            self.display(*self.selection(status), status)
            self.tool.changed.emit()

    def review_pick(self, ray):
        hit = self.tool.guide.hit(ray)
        if not hit:
            return
        pick = self.targets.pointer(hit, ray)
        if tip := pick.pick("tip"):
            self.highlight(tip[0], -1)
        elif edge := pick.pick("edge"):
            self.highlight(self.focus["root"], edge[0])

    def pointer(self, ray, press):
        if self.state.get("review", {}).get("token"):
            if press and self.state["review"]["ready"]:
                self.review_pick(ray)
            return
        self.track(ray, press)

    def configure(self, action, values):
        if not self.state.get("target"):
            return
        self.tool.guide.message = ""
        self.conflict = ()
        if action:
            self.action = action
        self.options.update(values)
        if self.tool.mode != "MEMBRANE_EDIT":
            if self.state["layer"] != self.controller.session.document.guiding_surface.active:
                self.controller.run("guide.checkpoint.select", dict(checkpoint=self.state["layer"]))
            self.tool.begin("MEMBRANE_EDIT")
        self.refresh()

    def capture(self, hit, ray):
        self.tool.guide.message = ""
        self.start = self.targets.pointer(hit, ray)
        self.captured = self.state
        self.tool.painting = True
        self.stroke = []

    def track(self, ray, press):
        hit = self.tool.guide.hit(ray)
        self.tool.hover = hit
        if press and hit and "target" in self.state:
            self.capture(hit, ray)
        if not self.tool.painting:
            return
        if not hit:
            self.cancel("Stroke left the visible guide. Try again.")
        elif not self.stroke or np.linalg.norm(np.subtract(hit, self.stroke[-1])) > .0001:
            self.end = self.targets.pointer(hit, ray)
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
            command, args = gesture(data, stroke, self.start, self.end)
            self.controller.run(command, args)
        except (ValueError, IndexError) as error:
            self.cancel(str(error))
        self.refresh()


def gesture(data, stroke, start, end):
    action = data["action"]
    base = dict(target=data["target"], generation=data["generation"])
    if action in PIN_TOOLS:
        return "tissue.pin", pin_gesture(data, stroke[-1], start)
    if action == "Thickness" or action == "Erase thickness":
        return "tissue.thickness", dict(target=data["tissue"], positions=stroke, side=data["side"],
                                        amount_mm=data["amount_mm"], radius_mm=data["radius_mm"],
                                        erase=action == "Erase thickness")
    if action in ("Arrow", "Move node", "Reverse", "Remove branch", "Delete arrow"):
        return "membrane.direction", dict(base, **direction(data, stroke, start))
    return "membrane.boundary", dict(base, **boundary(data, stroke, start, end))


def pin_gesture(data, point, start):
    target = dict(target=data["tissue"], side=data["side"])
    if data["action"] == "Add pin":
        return dict(target, action="add", position=point)
    key, _ = start.pick("pin", "Choose a numbered pin on this side.")
    if data["action"] == "Remove pin":
        return dict(target, action="remove", key=key)
    return dict(target, action="update", key=key, position=point)


def boundary(data, stroke, start, end):
    action = data["action"].lower().replace(" ", "_")
    if action == "hole":
        return dict(action=action, positions=stroke, freehand=True)
    brush = action in ("add", "erase")
    span = brush or action in ("insert", "remove_hole")
    reach = data["radius_mm"] / 1000 if brush else None
    hint = "Pick the edge of the outline." if span else "Start on a visible boundary point."
    (loop, point), xyz = start.pick("span" if span else "handle", hint, reach)
    args = dict(action=action, point=point, loop=loop, radius_mm=data["radius_mm"], single=data["single"])
    if action == "redraw":
        return redraw(args, stroke, end)
    if brush:
        return dict(args, positions=stroke)
    return dict(args, position=xyz if action == "insert" else stroke[-1])


def redraw(args, stroke, end):
    (loop, point), _ = end.pick("handle", "Finish on a visible boundary point.")
    if loop != args["loop"]:
        raise ValueError("Finish on the same outline.")
    return dict(args, end=point, positions=stroke[1:-1])


def direction(data, stroke, start):
    action, arrows = data["action"], data["arrows"]
    if action == "Arrow":
        return draw(arrows, membrane_boundary.simplify(stroke, set(), .001), start)
    if not arrows:
        raise ValueError("Draw an arrow first.")
    if action == "Move node":
        (arrow, node), _ = start.pick("node", "Drag a direction point.")
    else:
        (arrow, node), _ = start.pick("arrow", "Pick a visible arrow.")
    command = {"Move node": "move", "Reverse": "reverse", "Remove branch": "remove_branch", "Delete arrow": "delete"}
    return dict(action=command[action], arrow=arrow, node=node, positions=[stroke[-1]])


def draw(arrows, stroke, start):
    if len(stroke) < 2:
        raise ValueError("Drag from a tail or shaft to the tip.")
    picked = start.pick("arrow")
    if not picked:
        return dict(action="draw", positions=stroke)
    (key, node), point = picked
    arrow = next(a for a in arrows if a["id"] == key)
    parent = arrow["parents"][node]
    a, b = (np.asarray(arrow["positions"][i]) for i in (parent, node))
    return split(key, parent, node, a, b, np.asarray(point), stroke, start.radius)


def split(key, parent, node, a, b, point, stroke, tolerance):
    if np.linalg.norm(a-point) < tolerance:
        return dict(action="branch", arrow=key, node=parent, positions=stroke[1:])
    if np.linalg.norm(b-point) < tolerance:
        return dict(action="branch", arrow=key, node=node, positions=stroke[1:])
    return dict(action="branch", arrow=key, node=node, shaft=True, positions=[point.tolist(), *stroke[1:]])
