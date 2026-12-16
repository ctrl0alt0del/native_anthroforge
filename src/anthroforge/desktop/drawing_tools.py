"""One provisional creation gesture over shared native projection and authoring commands."""

from PySide6.QtCore import Property, QObject, Signal, Slot

from . import (
    branch_placement,
    drawing_context,
    guide_paint_tool,
    membrane_editor,
    muscle_paint_entry,
    muscle_paint_tool,
    scene_projection,
)
from .image_tools import context_owner

GUIDE_MODES = ("GUIDE_PAINT", "MEMBRANE_EDIT")
DRAWING_MODES = ("DRAW", "POINTS", "BRANCH", "CURSOR", *GUIDE_MODES)

DEFAULTS = dict(
    depth="VIEW",
    selected_only=False,
    first_plane=0,
    offset=0.0,
    relative=False,
    radius=1.0,
    method="REFIT",
    error=0.002,
    corner_angle=70.0,
    closed=False,
    auto_close=True,
    screen_error=True,
    error_pixels=8.0,
    image="",
)


class DrawingTools(QObject):
    changed = Signal()
    pointsAdded = Signal(list)
    resetPreview = Signal()
    curveCreated = Signal()

    def __init__(self, controller):
        super().__init__(controller)
        self.controller, self.mode, self.stroke, self.leases = controller, "", None, ()
        self.painting, self.hover, self.context, self.created = False, [], None, []
        self.options = dict(DEFAULTS)
        self.snapping = False
        self.targets = ()
        self.branch = branch_placement.BranchPlacement(controller)
        self.placement_mode = "POINTS"
        self.guide = guide_paint_tool.GuidePaintTool(self)
        self.membrane = membrane_editor.Editor(self)
        self.paint_entry = muscle_paint_entry.PaintEntry(self)
        self.muscle = muscle_paint_tool.MuscleTool(self)

    @Property("QVariantMap", notify=changed)
    def state(self):
        return dict(
            active=bool(self.mode),
            mode=self.mode,
            painting=self.painting,
            count=self.point_count(),
            hover=self.hover,
            options=self.options,
            branched=self.mode == "BRANCH",
            muscle=self.muscle.receipt,
            placement_mode=self.placement_mode, can_finish=self.can_finish_curve,
            **self.guide_state(),
        )

    def guide_state(self):
        return dict(
            muscle_entry=self.paint_entry.state(), membrane=self.membrane.state,
            editing_membrane=self.mode == "MEMBRANE_EDIT",
            guide=self.guide.receipt, choosing_interior=self.guide.select_interior,
            guide_active=self.uses_guide, boundary_ready=self.guide.boundary_ready,
            guide_message=self.guide.message, guide_pending=self.guide.preview_pending,
        )

    @Slot(str)
    def begin(self, mode):
        session = self.controller.session
        if session.history.before is not None or session.waiting_save:
            return
        if mode not in DRAWING_MODES:
            return
        if mode in GUIDE_MODES and not self.current_guide():
            return
        self.cancel()
        self.mode = mode if mode in DRAWING_MODES else ""
        if self.mode in ("POINTS", "BRANCH"):
            self.placement_mode = self.mode
        self.context = self.signature()
        self.activate_mode()

    @Slot(int, int)
    def highlightDirection(self, root, edge):
        self.membrane.highlight(root, edge)

    @Slot(str, "QVariantMap")
    def membraneAction(self, action, options):
        from .controller_actions import command_values

        self.membrane.configure(action, command_values(options))

    @Slot(str, "QVariantMap")
    def muscleAction(self, operation, arguments):
        from .controller_actions import command_values

        self.muscle.action(operation, command_values(arguments))

    def activate_mode(self):
        if self.mode == "MUSCLE_PAINT":
            self.muscle.enter()
        self.controller.authoring.setEditing(False)
        self.controller.viewport_view.cancelViewportTools(self)
        if self.uses_guide:
            scene_projection.publish(self.controller)
        self.changed.emit()

    @property
    def uses_guide(self):
        return self.mode in GUIDE_MODES and self.context == self.signature()

    def current_guide(self):
        from anthroforge.application import guide_landmarks, guide_layers

        session = self.controller.session
        layer = session.document.guiding_surface.active
        try:
            guide_layers.require_hit(session, layer)
            guide_landmarks.mesh(session.document, session.resources, layer)
        except ValueError as error:
            self.controller.message = str(error)
            self.controller.notify()
            return False
        return True

    @Slot()
    def dismissPaintEntry(self):
        self.paint_entry.clear()
        self.changed.emit()

    @Slot()
    def cancel(self):
        self.paint_entry.clear()
        mode, self.mode = self.mode, ""
        if mode == "MUSCLE_PAINT":
            self.muscle.service.cancel()
            self.muscle = muscle_paint_tool.MuscleTool(self)
        if mode == "GUIDE_PAINT":
            self.guide.invalidate()
        self.snapping = False
        self.clear_stroke()
        if mode in GUIDE_MODES:
            scene_projection.publish(self.controller)

    @Slot()
    def clearStroke(self):
        self.clear_stroke()

    def clear_stroke(self):
        if self.mode == "MUSCLE_PAINT":
            self.muscle.service.preview.clear()
        self.stroke, self.leases, self.hover, self.painting = None, (), [], False
        self.guide.clear()
        self.membrane.clear()
        self.branch.reset()
        self.resetPreview.emit()
        self.changed.emit()

    @Slot()
    def pickGuideInterior(self):
        if self.mode == "GUIDE_PAINT":
            self.guide.pick_interior()
            self.changed.emit()

    @Slot()
    def addCurve(self):
        result = self.controller.run("curve.create", dict(owner=context_owner(self.controller)))
        if result:
            self.cancel()
            self.controller.selection_view.select(result)
            self.controller.authoring.setEditing(True)

    @Slot(str)
    def traceImage(self, target):
        if self.controller.session.history.before is not None:
            return
        self.cancel()
        self.options = dict(self.options, depth="IMAGE", image=target)
        self.begin("DRAW")

    def signature(self):
        session = self.controller.session
        return (session.document.id, session.active_workspace,
                session.document.guiding_surface.active)

    def synchronize(self):
        if self.context != self.signature():
            self.context, self.created = self.signature(), []
            self.cancel()
        if self.uses_guide and not self.guide.is_current():
            self.cancel()
        if self.mode == "GUIDE_PAINT":
            self.guide.synchronize()
        elif self.mode == "MUSCLE_PAINT":
            self.muscle.synchronize()
        self.membrane.refresh()
        self.select_created()
        self.paint_entry.synchronize()

    def select_created(self):
        published = [
            key for key in self.created if key in self.controller.session.document.registry.records
        ]
        self.created = [key for key in self.created if key not in published]
        if published and not self.mode:
            self.controller.selection_view.select(published[-1])

    @Slot(str, "QVariant")
    def setting(self, key, value):
        if key not in self.options or (self.stroke and self.stroke.count):
            return
        candidate = dict(self.options, **{key: value})
        try:
            drawing_context.validate_settings(candidate)
            self.options = candidate
            self.clear_stroke()
        except (ValueError, TypeError) as error:
            self.controller.message = str(error)
            self.controller.notify()

    @Slot("QVariantList")
    def viewChanged(self, normal):
        if self.stroke is not None and self.options["depth"] != "IMAGE":
            self.stroke.view(normal)

    @Slot(bool)
    def setSnapping(self, enabled):
        self.snapping = enabled

    @Slot("QVariantList", bool)
    def setProjection(self, origin, perspective):
        self.branch.camera, self.branch.perspective = origin, perspective

    @Slot("QVariantList", "QVariantList", bool)
    def pointer(self, ray, normal, press):
        if not self.mode or self.controller.session.waiting_save:
            return
        try:
            self.dispatch_pointer(ray, normal, press)
        except ValueError as error:
            self.hover = []
            if press:
                self.controller.message = str(error)
                self.controller.notify()
        self.changed.emit()

    def dispatch_pointer(self, ray, normal, press):
        if self.mode == "MEMBRANE_EDIT":
            self.membrane.pointer(ray, press)
        elif self.mode == "MUSCLE_PAINT":
            self.muscle.pointer(ray, press)
        elif self.mode == "GUIDE_PAINT":
            self.guide.pointer(ray, press)
        elif self.mode == "CURSOR":
            self.place_cursor(ray, press)
        else:
            self.update_stroke(ray, normal, press)

    def update_stroke(self, ray, normal, press):
        if self.mode == "BRANCH" and not self.branch.source:
            return branch_placement.update(self, ray, normal, press)
        if self.stroke is None or (press and self.stroke.count == 0):
            self.stroke = drawing_context.capture(self, normal)
        self.stroke.snapping(self.snapping and self.mode in ("POINTS", "BRANCH"))
        self.hover = self.stroke.probe(ray)[:3]
        if press or (self.mode == "DRAW" and self.painting):
            start = self.stroke.count
            substeps = drawing_context.substeps(self.options, self.mode)
            self.stroke.append(ray, substeps, sample=self.mode == "DRAW")
            self.pointsAdded.emit(self.stroke.read(start).tolist())
            self.painting = self.mode == "DRAW"

    def place_cursor(self, ray, press):
        from .curve_interaction import surface_hit

        hit = surface_hit(self.controller, ray[:3], ray[3:6], exclude_current=False)
        self.hover = hit.get("point", [])
        if press and self.hover:
            self.controller.run(
                "cursor.place.surface",
                dict(origin=ray[:3], direction=ray[3:6], targets=self.controller.snap_ids),
            )
            self.cancel()

    @Slot()
    def release(self):
        if self.mode == "MEMBRANE_EDIT":
            return self.membrane.release()
        if self.mode == "MUSCLE_PAINT":
            return self.muscle.release()
        if self.mode == "GUIDE_PAINT":
            return self.guide.release()
        if self.mode == "DRAW" and self.painting:
            self.finish()

    def point_count(self):
        if self.mode == "GUIDE_PAINT":
            return sum(map(len, self.guide.segments))
        return self.stroke.count if self.stroke else 0

    @Slot()
    def finish(self):
        if self.mode == "MUSCLE_PAINT":
            return self.muscle.finish()
        if self.mode == "MEMBRANE_EDIT":
            return
        if self.mode == "GUIDE_PAINT":
            return self.guide.commit()
        self.finish_curve()

    @property
    def can_finish_curve(self):
        minimum = 3 if self.options["closed"] else 2
        return self.stroke is not None and self.stroke.count >= minimum

    @Slot(result=bool)
    def finishDraft(self):
        if self.mode == "GUIDE_PAINT":
            return self.guide.commit()
        return self.finish_curve() if self.mode in ("POINTS", "BRANCH") else False

    def finish_curve(self):
        if not self.can_finish_curve:
            self.require_more_points()
            return False
        samples = self.stroke.read().tolist()
        args = dict(owner=context_owner(self.controller))
        result = self.submit(samples, args)
        if not result:
            return False
        self.created.append(result if isinstance(result, str) else result["object_id"])
        if self.mode in ("POINTS", "BRANCH"):
            self.mode = ""
        self.clear_stroke()
        self.curveCreated.emit()
        return True

    def require_more_points(self):
        count = "three" if self.options["closed"] else "two"
        self.controller.message = f"Place at least {count} points."
        self.controller.notify()

    def submit(self, samples, args):
        args["projection"] = drawing_context.placement(self)
        if self.mode in ("POINTS", "BRANCH"):
            args.update(
                points=drawing_context.point_records(samples), closed=self.options["closed"]
            )
            args.update(
                values=[0, 0, 0, 0, 0, 0, 1, 1, 1],
                engine="POLYLINE" if self.options["method"] == "POLYLINE" else "BEZIER",
            )
            return self.submit_points(args)
        settings = drawing_context.finish_settings(self)
        return self.controller.run("curve.draw", dict(args, points=samples, settings=settings))

    @Slot()
    def removeLast(self):
        if self.mode not in ("POINTS", "BRANCH") or self.stroke is None:
            return
        self.stroke.pop()
        if not self.stroke.count:
            self.branch.source = {}
        self.resetPreview.emit()
        self.pointsAdded.emit(self.stroke.read().tolist())
        self.changed.emit()

    def submit_points(self, args):
        if self.mode == "BRANCH":
            args.pop("values", None)
            return self.controller.run("curve.branch.create", dict(args, source=self.branch.source))
        return self.controller.run("curve.create", args)
