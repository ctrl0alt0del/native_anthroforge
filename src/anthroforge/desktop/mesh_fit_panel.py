"""Only selected imports expose tools. Each gesture submits a single application command."""

from PySide6.QtCore import Property, QObject, Signal, Slot

from anthroforge.application import guide_layers
from anthroforge.application.mesh_fit import checkpoint, placement, service

from . import mesh_fit_scene, scene_projection
from .controller_actions import local_path
from .studio_panel import StudioPanel


class MeshFitPanel(QObject):
    changed = Signal()
    requested = Signal()

    def __init__(self, controller):
        super().__init__(controller)
        self.controller = controller
        self._studio = StudioPanel(self)
        self.scene = mesh_fit_scene.Scene(self)
        self.last = self.plane_key = self.pending = None
        self.tools = {}
        self.views = {}
        self.radii = {}
        self.expanded = set()
        self.error = self.import_error = ""
        self.editing = False
        controller.changed.connect(self.sync)
        controller.selectionChanged.connect(self.selected)

    @Property(StudioPanel, constant=True)
    def studio(self):
        return self._studio

    @property
    def session(self):
        return self.controller.session

    @property
    def active(self):
        key = self.controller.selection
        return next((d for d in self.session.mesh_fit.drafts if d.id == key), None)

    def records(self):
        return {d.id: mesh_fit_scene.record(d) for d in self.session.mesh_fit.drafts}

    @property
    def editing_draft(self):
        return self.active if self.editing else None

    @Slot(bool)
    def setEditing(self, enabled):
        self.editing = enabled
        self.scene.drag = None
        if self.session.mesh_fit.drafts:
            scene_projection.publish(self.controller)

    def selected(self):
        self.error = ""
        self.scene.drag = None
        self.sync()
        if self.session.mesh_fit.drafts:
            scene_projection.publish(self.controller)

    def mode(self, draft):
        return self.views.get(draft.id, "Compare")

    def planes(self, draft):
        key = (draft, self.session.document.mirror_rules, self.session.document.guiding_surface)
        if key != self.plane_key:
            self.reflections = mesh_fit_scene.effective_planes(self.session, draft)
            self.plane_key = key
        return self.reflections

    def sync(self):
        fit = self.session.mesh_fit
        job = self.session.scheduler.registry.by_id.get(fit.job)
        stamp = (fit.drafts, self.controller.selection, fit.job, job.state if job else "",
                 fit.choices.copy(), self.import_error, self.pending,
                 self.session.document.guiding_surface, self.error,
                 service.unfinished(self.session))
        if stamp != self.last:
            self.last = stamp
            self.plane_key = None
            self.changed.emit()

    def pump(self):
        self._studio.refresh()
        fit = self.session.mesh_fit
        if self.scene.drag and self.scene.drag[0] is not self.active:
            self.scene.drag = None
        if self.controller.scene_projection.imports is not fit.drafts:
            if self.pending == fit.job and any(d.id == fit.published for d in fit.drafts):
                self.controller.selection = fit.published
                self.pending = None
            scene_projection.refresh(self.controller)
            self.controller.notify()
        self.sync()

    @Property("QVariantMap", notify=changed)
    def state(self):
        fit = self.session.mesh_fit
        job = self.session.scheduler.registry.by_id.get(fit.job)
        current = self.active
        failure = job.error if job and job.state == "failed" else ""
        error = failure if current and fit.job_owner == current.id else ""
        load_error = failure if self.pending and self.pending == fit.job else ""
        result = dict(busy=bool(job and job.active), error=self.error or error,
                      importError=self.import_error or load_error, label=job.label if job else "",
                      unfinished=service.unfinished(self.session), active=bool(current))
        if current:
            result.update(self.details(current))
        return result

    def details(self, d):
        info = service.describe(self.session, d)
        mode = self.mode(d) if d.result else "Mesh"
        tool = self.tools.get(d.id, "Adjust" if info["docked"] else "Move")
        if not info["docked"] and tool not in ("Move", "Turn", "Select"):
            tool = "Move"
        nodes = d.pose.docked.tolist() if info["docked"] else []
        lines = [list(line) for line in d.rig.lines] if nodes else []
        rules = self.planes(d) if info["current"] and d.mirror else ()
        return info | dict(mode=mode, tool=tool, nodes=nodes, lines=lines,
                           planes=len({p.frame for p in rules}), instances=len(rules),
                           radius=self.radii.get(d.id, 12), labelTarget=self.label(d.target),
                           all_parts=d.id in self.expanded, marks=mesh_fit_scene.markers(d))

    def label(self, target):
        doc = self.session.document
        return next((guide_layers.label(doc, row) for row in doc.guiding_surface.layers
                     if row.id == target.checkpoint), "Missing checkpoint")

    @Slot()
    def request(self):
        self.pending = None
        self.import_error = ""
        self.sync()
        self.requested.emit()

    @Slot(str, float, bool)
    def load(self, path, units, y_up):
        self.import_error = ""
        args = dict(path=local_path(path), units=units, y_up=y_up)
        self.pending = self.controller.run("mesh_import.open", args)
        if not self.pending:
            self.import_error = self.controller.message
        self.sync()

    def fail(self, error):
        self.error = str(error)
        self.sync()

    @Slot(str, "QVariantMap")
    def run(self, operation, arguments):
        draft = self.active
        self.error = ""
        if operation == "mesh_fit.cancel":
            self.controller.run(operation, {})
            return
        if not draft:
            return
        result = self.controller.run(operation, dict(mesh=draft.id, **arguments))
        if result is None:
            self.fail(self.controller.message)
        elif operation == "mesh_footprint.approve":
            self.controller.selection_view.select(result[0])
        else:
            self.after(draft.id, operation, arguments, result)

    def after(self, key, operation, args, result):
        if args.get("action") == "duplicate":
            self.controller.selection_view.select(result)
        if args.get("action") == "dock":
            self.option("tool", "Adjust")
        if operation == "mesh_footprint.preview":
            self.option("view", "Compare")
            self.option("tool", "Select")

    @Slot(str, str)
    def option(self, name, value):
        if not self.active:
            return
        if name == "parts":
            (self.expanded.add if value == "all" else self.expanded.discard)(self.active.id)
        elif name == "radius":
            self.radii[self.active.id] = int(value)
        else:
            target = self.tools if name == "tool" else self.views
            target[self.active.id] = value
        self.changed.emit()
        scene_projection.publish(self.controller)

    @Slot("QVariantMap", int, float, bool)
    def gesture(self, ray, index, angle, finish):
        draft = self.editing_draft
        if not draft:
            return
        self.scene.drag = None
        try:
            checkpoint.require(self.session, draft)
            args = self.arguments(draft, ray, index, angle)
            if finish:
                self.run("mesh_fit.edit", args)
            else:
                self.preview(draft, args)
        except (ValueError, KeyError) as exc:
            self.fail(exc)
        scene_projection.publish(self.controller)

    @Slot("QVariantList", "QVariantList", result="QVariantList")
    def visiblePoints(self, points, rays):
        draft = self.editing_draft
        if not points or not draft or not checkpoint.current(self.session, draft):
            return []
        return mesh_fit_scene.visible_points(self.scene.support(draft), points, rays)

    def arguments(self, draft, ray, index, angle):
        tool = self.details(draft)["tool"]
        if tool == "Turn":
            return dict(action="transform", heading=angle)
        point = self.scene.position(draft, ray)
        if tool == "Adjust":
            return dict(action="control", index=index, point=point)
        if tool == "Move":
            return dict(action="move", point=point)
        axis = [-value for value in ray["direction"]]
        return dict(action="mark", kind=tool.lower(), point=point, axis=axis,
                    radius_mm=self.radii.get(draft.id, 12))

    def preview(self, draft, args):
        guide = self.scene.support(draft)
        if args["action"] == "move":
            pose = placement.move(guide, draft.pose, args["point"])
        elif args["action"] == "control":
            pose = placement.adjust(guide, draft.rig, draft.pose, args["index"], args["point"])
        elif args["action"] == "transform":
            pose = placement.change(draft.pose, heading=args["heading"])
        else:
            return
        self.scene.drag = (draft, pose)

    @Slot()
    def cancelDrag(self):
        self.scene.drag = None
        scene_projection.publish(self.controller)
