"""View-local section controls; contours share the inspection job lifecycle."""

from math import hypot, isfinite

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from anthroforge.application import inspection_surfaces, tissue_sections
from anthroforge.application import tissue_inspection as inspection
from anthroforge.application.inspection_context import scene_signature
from anthroforge.native import scene

from . import section_queries
from .tissue_inspection_tools import displayed_stage


class SectionTools(QObject):
    changed = Signal()

    def __init__(self, controller):
        super().__init__(controller)
        self.controller, self.enabled, self.target = controller, False, ""
        self.axis, self.position, self.flip, self.cut, self.whole_scene = 0, 0.0, False, True, False
        self.reports, self.error, self.context, self.requested = [], "", None, None
        self.pick_cache = []
        self.receipt = None
        self.custom_normal = (1.0, 0.0, 0.0)
        self.crop_request = None
        self.stage, self.selection = "final", ""
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(60)
        self.timer.timeout.connect(self.submit)

    @property
    def normal(self):
        if self.axis == 3:
            return self.custom_normal
        return tuple(int(self.axis == i) for i in range(3))

    @property
    def plane(self):
        return tissue_sections.view_plane(self.axis, self.normal, self.position, self.flip)

    @Property("QVariantMap", notify=changed)
    def state(self):
        return dict(
            enabled=self.enabled,
            target=self.target,
            stage=self.stage,
            axis=self.axis,
            normal=list(self.normal),
            position=self.position,
            flip=self.flip,
            cut=self.cut,
            wholeScene=self.whole_scene,
            plane=self.plane,
            error=self.error,
        )

    def applies(self, owner):
        return self.enabled and self.cut and (self.whole_scene or owner == self.target)

    def restore(self, settings, report):
        self.target, self.stage = settings["target"], settings.get("stage", "final")
        self.enabled, self.axis, self.position = True, settings["axis"], settings["position"]
        self.custom_normal = tuple(settings.get("normal") or (1.0, 0.0, 0.0))
        self.flip, self.cut, self.whole_scene = (
            settings["flip"],
            settings["cut"],
            settings["wholeScene"],
        )
        self.selection = self.controller.selection
        self.reports, self.requested, self.pick_cache = report["surfaces"], report["plane"], []
        self.timer.stop()
        self.changed.emit()

    @Slot(result="QVariantMap")
    def snapshot(self):
        return dict(self.state, contours=self.reports)

    def planes(self, owners):
        for previous, planes in self.pick_cache:
            if previous is owners:
                return planes
        value = [self.plane if self.applies(key) else [0, 0, 0, 0] for key in owners]
        self.pick_cache = [(owners, value), *self.pick_cache[:1]]
        return value

    @Slot(bool)
    def enable(self, enabled):
        if not enabled:
            return self.cancel()
        self.attempt(self.start)

    def start(self):
        controller = self.controller
        controller.authoring.setEditing(False)
        controller.viewport_view.cancelViewportTools()
        tool = controller.tissue_inspection
        stage = (
            tool.stage or displayed_stage(controller.session, controller.selection)
            if controller.selection_view.selectedData.get("is_tissue")
            else "final"
        )
        self.start_surface(controller.selection, stage)

    @Slot(str, str)
    def inspect(self, target, stage):
        self.attempt(lambda: self.start_surface(target, stage))

    def start_surface(self, target, stage):
        surface = inspection_surfaces.get(self.controller.session, target, stage)
        surface.mesh(self.controller.session)
        self.target, self.stage, self.selection = (
            surface.target,
            surface.stage,
            self.controller.selection,
        )
        self.enabled = True
        self.center()
        self.synchronize()
        self.changed.emit()

    @Slot()
    def cancel(self):
        self.enabled, self.reports, self.requested = False, [], None
        self.pick_cache = []
        self.timer.stop()
        inspection.cancel(self.controller.session, "section")
        self.changed.emit()

    @Slot()
    def center(self):
        session = self.controller.session
        surface = inspection_surfaces.get(session, self.target, self.stage)
        bounds = scene.bounds(session.engine, [surface.mesh(session).handle], [surface.frame])
        self.position = sum(n * (bounds[i] + bounds[i + 3]) / 2 for i, n in enumerate(self.normal))
        self.invalidate()

    @Slot(str, "QVariant")
    def setting(self, name, value):
        if name == "axis" and int(value) in range(4):
            self.axis = int(value)
            self.center()
        elif name == "normal":
            if len(value) != 3 or not all(map(isfinite, value)) or not hypot(*value):
                return
            self.custom_normal = tuple(n / hypot(*value) for n in value)
            self.axis = 3
        elif name == "position" and isfinite(float(value)):
            self.position = float(value)
        elif name in ("flip", "cut", "whole_scene"):
            setattr(self, name, bool(value))
        self.invalidate()

    def invalidate(self):
        self.reports, self.pick_cache, self.requested = [], [], None
        self.receipt = None
        self.timer.start()
        self.changed.emit()

    def synchronize(self):
        self.consume_crop()
        if not self.enabled:
            return
        if self.controller.selection != self.selection or self.controller.authoring.editing:
            return self.cancel()
        context = (
            scene_signature(self.controller.session.document),
            id(self.controller.tissue_inspection.model.displayed),
            self.plane,
        )
        if context != self.context:
            self.context = context
            self.invalidate()
        self.receive()

    def consume_crop(self):
        request = self.controller.session.tissue_inspection.crop
        if request is self.crop_request:
            return
        self.crop_request = request
        if not request or request.target != self.controller.selection:
            return
        if not request.settings.enabled:
            return self.cancel()
        self.enabled, self.cut, self.whole_scene, self.flip = True, True, False, False
        self.target = self.selection = request.target
        self.stage, self.axis = "final", 3
        self.custom_normal, self.position = request.plane[:3], -request.plane[3]
        self.invalidate()

    def submit(self):
        self.attempt(self.request)

    def request(self):
        surfaces = section_queries.displayed(self)
        if not self.enabled or not surfaces:
            return
        self.requested = list(self.plane)
        inspection.start(
            self.controller.session,
            "section",
            self.target,
            stage=self.stage,
            plane=self.plane,
            surfaces=surfaces,
        )

    def receive(self):
        value = self.controller.session.tissue_inspection.values.get("section")
        stamp = (
            (id(self.controller.session.document), value.job, value.state, id(value.asset))
            if value
            else None
        )
        if stamp == self.receipt:
            return
        self.receipt = stamp
        self.update_report()

    def update_report(self):
        status = inspection.status(self.controller.session, "section")
        report = status.get("report", {})
        rows = (
            report.get("surfaces", [])
            if status["state"] == "ready" and report.get("plane") == self.plane
            else []
        )
        error = status.get("error", "")
        if rows != self.reports or error != self.error:
            self.reports, self.error = rows, error
            self.changed.emit()

    def attempt(self, action):
        try:
            action()
        except (ValueError, KeyError) as error:
            self.error = str(error)
            self.changed.emit()
