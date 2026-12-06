"""Transient curve insertion and snapping; authored edits use shared commands."""

from time import perf_counter

from PySide6.QtCore import Property, QObject, Signal, Slot

from anthroforge.native import curve_queries, scene

from . import authoring_state, curve_context, presentation


class CurveInteraction(QObject):
    changed = Signal()

    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.preview, self.snap = {}, {}
        self.offset = 0.0
        self.query = None
        self.context = None
        self.confirmation = None

    @Property("QVariantMap", notify=changed)
    def state(self):
        return dict(preview=self.preview, snap=self.snap, offset=self.offset)

    def rebuild(self):
        editor, controller = self.editor, self.editor.controller
        entity, curves = curve_context.owner(editor), curve_context.curves(editor)
        enabled = editor.editing and editor.category == "CURVE" and curves
        self.query = make_query(controller.session, entity, curves) if enabled else None
        self.context = authoring_state.cache_key(editor)
        self.clearPreview()

    @Slot()
    def clearPreview(self):
        if self.preview:
            self.preview = {}
            self.changed.emit()

    @Slot()
    def clearSnap(self):
        self.confirmation = None
        if self.snap or self.offset:
            self.snap = {}
            self.offset = 0.0
            self.changed.emit()

    @Slot(float)
    def adjustOffset(self, amount):
        self.offset = max(0.0, self.offset + amount)
        self.changed.emit()

    @Slot()
    def resetOffset(self):
        if self.offset:
            self.offset = 0.0
            self.changed.emit()

    @Slot("QVariantList", "QVariantList")
    def updatePreview(self, origin, direction):
        editor = self.editor
        data = editor.controller.selection_view.selectedData
        eligible = self.query and editor.visible and data.get("pickable")
        if not eligible or editor.controller.session.history.before is not None:
            return self.clearPreview()
        started = perf_counter()
        preview = self.query.closest(origin, direction)
        editor.controller.session.scheduler.metrics.observe(
            "curve_projection", perf_counter() - started
        )
        self.preview = preview if 1e-4 < preview.get("parameter", 0) < 1 - 1e-4 else {}
        self.changed.emit()

    @Slot("QVariantList", "QVariantList", result="QVariantMap")
    def splitPreview(self, origin, direction):
        if self.query and self.context == authoring_state.cache_key(self.editor):
            return self.query.closest(origin, direction)
        return {}

    @Slot(str, str, int, float, result=bool)
    def splitBody(self, entity, curve, segment, parameter):
        controller = self.editor.controller
        if entity != controller.selection or controller.selection_view.selectedData.get("readonly"):
            return False
        args = dict(entity=entity, curve=curve, segment=segment, parameter=parameter)
        result = controller.run("scp.split_at", args)
        if result:
            self.editor.setEditing(False)
            controller.selection_view.select(result["controls"][0])
        return bool(result)

    @Slot(result=bool)
    def insert(self):
        if not self.preview or self.context != authoring_state.cache_key(self.editor):
            return False
        controller, preview = self.editor.controller, self.preview.copy()
        try:
            point = insert_point(controller, preview)
            controller.refresh()
            self.select_inserted(preview["curve"], point)
            return True
        except ValueError as error:
            controller.message = str(error)
            controller.notify()
            return False

    def select_inserted(self, curve, point):
        ref = dict(
            owner=self.editor.controller.selection, curve=curve, point=point, part="position"
        )
        self.editor.selectComponent(authoring_state.component_key(ref), False)

    @Slot("QVariantList", "QVariantList", float, bool, result="QVariantMap")
    def pressPoint(self, origin, direction, radius, extend):
        editor = self.editor
        if not editor.visible or not editor.controller.selection_view.selectedData.get("pickable"):
            return {}
        index = editor._point_index.pick(origin, direction, radius)
        ref = editor.rows[index][0] if 0 <= index < len(editor.rows) else {}
        if not ref.get("curve"):
            return {}
        key = authoring_state.component_key(ref)
        return self.pressComponent(key, extend)

    @Slot(str, bool, result="QVariantMap")
    def pressComponent(self, key, extend):
        editor = self.editor
        row = editor._component_lookup.get(key)
        if not row or not row.get("curve") or not presentation.component(editor, row, True):
            return {}
        if not editor.visible or not editor.controller.selection_view.selectedData.get("pickable"):
            return {}
        if not extend and key not in editor.selection:
            editor.selectComponent(key, False)
        editor.drag_anchor = key
        return dict(key=key, position=row["world"])

    @Slot(bool)
    def beginPointDrag(self, extend):
        editor = self.editor
        if editor.drag_anchor not in editor.selection:
            editor.selectComponent(editor.drag_anchor, extend)

    @Slot(bool)
    def clickPoint(self, extend):
        if extend:
            self.editor.selectComponent(self.editor.drag_anchor, True)

    @Slot("QVariantList", "QVariantList", "QVariantList", bool, result="QVariantList")
    def movement(self, origin, direction, values, enabled):
        editor = self.editor
        if not enabled:
            self.resetOffset()
        anchor = snap_anchor(editor) if enabled else None
        self.snap = surface_hit(editor.controller, origin, direction, self.offset) if anchor else {}
        self.remember(origin, direction)
        self.changed.emit()
        if not self.snap:
            return values
        return [
            *(value - base for value, base in zip(self.snap["point"], anchor, strict=True)),
            *values[3:],
        ]

    def remember(self, origin, direction):
        self.confirmation = None
        if self.snap:
            self.confirmation = dict(origin=origin, direction=direction, offset=self.offset)

    def confirm(self):
        if self.confirmation is None:
            return
        editor, controller = self.editor, self.editor.controller
        refs = [r for r, _, _ in editor.drag_rows if r.get("curve")]
        targets = [key for key in controller.snap_ids if key != controller.selection]
        controller.session.command(
            "surface.snap.curves",
            components=refs,
            targets=targets,
            anchor=snap_row(editor)[0],
            **self.confirmation,
        )
        self.confirmation = None


def snap_anchor(editor):
    row = snap_row(editor)
    return row[1] if row else None


def snap_row(editor):
    rows = [(ref, world) for ref, world, _ in editor.drag_rows if ref["part"] == "position"]
    preferred = getattr(editor, "drag_anchor", "")
    return next(
        (row for row in rows if authoring_state.component_key(row[0]) == preferred),
        rows[0] if rows else None,
    )


def surface_hit(controller, origin, direction, offset=0.0, exclude_current=True):
    started = perf_counter()
    from .section_queries import pick_scene

    hits = pick_scene(
        controller,
        origin,
        direction,
        controller.snap_ids,
        controller.snap_handles,
        controller.snap_matrices,
    )
    controller.session.scheduler.metrics.observe("surface_snap", perf_counter() - started)
    hit = eligible_hit(controller, hits, exclude_current)
    return surface_record(controller, hit, offset) if hit is not None else {}


def eligible_hit(controller, hits, exclude_current):
    return next(
        (
            h
            for h in hits
            if not exclude_current or controller.snap_ids[int(h[0])] != controller.selection
        ),
        None,
    )


def surface_record(controller, hit, offset=0.0):
    from .scene_state import hit_record

    index = int(hit[0])
    record = hit_record(controller.snap_ids, hit)
    snapped = scene.surface_snap(
        controller.session.engine,
        int(controller.snap_handles[index]),
        controller.snap_matrices[index],
        int(hit[3]),
        record["point"],
        offset,
    )
    return dict(record, surface=record["point"], **snapped)


def make_query(session, entity, curves):
    editable = tuple(c for c in curves if c.engine != "PARAMETRIC")
    return (
        curve_queries.CurveQuery(session.engine, editable, curve_context.frame(session, entity))
        if editable
        else None
    )


def insert_point(controller, preview):
    args = {key: preview[key] for key in ("curve", "segment", "parameter")}
    operation = (
        "curve.subdivide"
        if controller.selection_view.selectedData.get("is_construction")
        else "curve.split"
    )
    if operation == "curve.split":
        args["entity"] = controller.selection
    return controller.session.command(operation, **args)
