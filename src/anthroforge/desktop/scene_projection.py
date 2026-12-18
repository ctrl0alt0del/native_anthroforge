"""Incremental scene metadata, separate from authored definitions and render leases."""

from anthroforge.application.dependencies import closure
from anthroforge.application.object_frames import Frames
from anthroforge.application.transform_policy import object_reason
from anthroforge.core.entities import descendants
from anthroforge.core.results import Port, geometry_asset

from . import browser_tree, mirror_scene, scene_state, surface_scene, tissue_projection
from .construction_changes import ConstructionChanges, relationships_changed
from .property_projection import PropertyProjection
from .workspace_projection import scene_key


def entity_key(entity, parent, workspace):
    fields = ("name", "parent", "matrix", "geometry_offset", "attachment", "color", "update_mode")
    fields += ("status", "error", "joint")
    support = (parent.matrix, parent.geometry_offset, geometry_asset(parent)) if parent else None
    return (
        *(getattr(entity, key) for key in fields),
        geometry_asset(entity),
        entity.primitive.kind if entity.primitive else None,
        support,
        scene_key(workspace),
    )


def structural_changes(changes):
    return (
        changes.reset
        or bool(changes.document & {"entities.order", "controls.order"})
        or any(values & {"@membership", "parent"} for values in changes.entities.values())
        or any("@membership" in values for values in changes.controls.values())
    )


def control_targets(document, changes, full):
    if full or control_relationships_changed(changes):
        return set(document.index.controls)
    owners = {
        key
        for key, fields in changes.entities.items()
        if fields & {"matrix", "geometry_offset", "result", "asset", "attachment"}
    }
    seeds = {Port(key, output) for key in owners for output in ("pose", "geometry")}
    seeds.update(Port(key, output) for key in changes.controls for output in ("control",))
    seeds.update(Port(key, "pose") for key in changes.objects)
    affected = closure(document.index.structure.dependencies.consumers, seeds)
    return set(changes.controls) | {p.owner for p in affected if p.owner in document.index.controls}


def control_relationships_changed(changes):
    fields = (*changes.entities.values(), *changes.controls.values(), *changes.objects.values())
    return "attachments_enabled" in changes.document or any(
        value & {"bindings", "follow", "parent", "attachment"} for value in fields
    )


def anatomy_rows(document, records, cached=None):
    anatomy = document.registry.anatomy
    children = {}
    for key in anatomy:
        row = records[key]
        parent = row["parent"] if row["parent"] in anatomy else ""
        children.setdefault(parent, []).append(row)
    pending = [(row, 0) for row in reversed(children.get("", ()))]
    result = []
    while pending:
        row, depth = pending.pop()
        result.append(anatomy_row(row, depth, cached))
        pending.extend((child, depth + 1) for child in reversed(children.get(row["id"], ())))
    return result


def anatomy_row(row, depth, cached):
    last = cached.get(row["id"]) if cached else None
    if last and last[0] is row and last[1]["depth"] == depth:
        return last[1]
    return dict(row, depth=depth)


class SceneProjection:
    def __init__(self, controller):
        self.controller = controller
        self.session, self.cursor, self.workspace = None, -1, None
        self.context = ""
        self.journal = None
        self.records, self.keys, self.order = {}, {}, []
        self.view, self.selected = PropertyProjection(controller), PropertyProjection(controller)
        self.browser_objects = []
        self.imports = ()
        self.reset_projection_cache()
        self.view.synchronize(dict(rows=[], parents=[], browserObjects=self.browser_objects))
        self.selection = ()
        self._parent_key, self._parents = None, []
        self.construction_changes = ConstructionChanges()

    def reset_projection_cache(self):
        self.annotated_rules = None
        self.render_cache = {}
        self.anatomy_cache = {}

    def synchronize(self):
        session = self.controller.session
        self.require_context(session)
        changes = session.changes.since(self.cursor if session is self.session else -1)
        full = structural_changes(changes) or scene_key(self.workspace) != scene_key(
            session.workspace
        )
        self.update_records(changes, full, structural_changes(changes))
        self.prune_records()
        self.synchronize_objects(changes, full)
        self.remember(session)
        sources = mirror_scene.annotated(self)
        self.publish_records(browser_tree.changed(changes, full))
        mirror_scene.synchronize(self, sources)
        self.synchronize_selection()

    def require_context(self, session):
        if self.context == session._editing.key and self.journal is session.changes:
            return
        self.journal = session.changes
        self.context, self.cursor, self.workspace = session._editing.key, -1, None
        self.reset_projection_cache()
        self.keys.clear()
        self.controller.construction.keys.clear()
        self.construction_changes = ConstructionChanges()

    def consume_camera_changes(self):
        session = self.controller.session
        if (
            self.session is not session
            or self.journal is not session.changes
            or self.context != session._editing.key
            or self.controller.last_workspace != session.active_workspace
        ):
            return False
        if not session.changes.since(self.cursor).only_workspace({"camera", "orthographic"}):
            return False
        self.remember(session)
        return True

    def synchronize_objects(self, changes, full):
        session = self.controller.session
        targets = self.construction_changes.targets(session.document, changes, full)
        if relationships_changed(changes):
            self.controller.construction.keys.clear()
            for key in session.document.registry.authored:
                self.keys.pop(key, None)
        frames = Frames(session.engine, session.document)
        tissue_projection.synchronize(self, targets, frames)
        self.controller.construction.synchronize(targets, frames)

    def remember(self, session):
        self.session = session
        self.cursor = session.changes.serial
        self.workspace = session.workspace

    def publish_records(self, update_browser=False):
        rows = [self.records[key] for key in self.order]
        anatomy = anatomy_rows(self.controller.session.document, self.records, self.anatomy_cache)
        self.anatomy_cache = {row["id"]: (self.records[row["id"]], row) for row in anatomy}
        if update_browser:
            document = self.controller.session.document
            records = self.controller.construction.records
            self.browser_objects = browser_tree.references(document, records)
        self.imports = self.controller.session.mesh_fit.drafts
        objects = [*self.browser_objects, *self.controller.mesh_fit.records().values()]
        fields = dict(rows=anatomy, parents=self.parents(), browserObjects=objects)
        self.view.synchronize(fields)
        self.controller.rows = rows

    def render_records(self, originals):
        updated = {}
        rows = []
        for row in mirror_scene.rows(self.controller, originals):
            last = self.render_cache.get(row["id"])
            if last is None or last[0] is not row:
                last = (row, render_record(row))
            updated[row["id"]] = last
            rows.append(last[1])
        self.render_cache = updated
        return rows

    def prune_records(self):
        document = self.controller.session.document
        live = set(document.registry.anatomy) | document.index.controls.keys()
        self.order = [key for key in self.order if key in live]
        self.records = {key: row for key, row in self.records.items() if key in live}
        self.keys = {key: value for key, value in self.keys.items() if key in live}

    def update_records(self, changes, full, structural):
        session, document = self.controller.session, self.controller.session.document
        entities = document.index.entities
        if structural:
            self.order = [*document.index.structure.order, *(c.id for c in document.controls)]
            self.records = {key: row for key, row in self.records.items() if key in self.order}
            self.keys = {key: value for key, value in self.keys.items() if key in self.order}
        targets = set(entities) if full or structural else set(changes.entities)
        for key in changes.entities:
            targets.update(document.index.structure.children.get(key, ()))
        self.update_entities(entities, targets, session.workspace)
        self.update_controls(document, changes, full or structural)

    def update_controls(self, document, changes, full):
        for key in control_targets(document, changes, full):
            if key in document.index.controls:
                self.records[key] = scene_state.control_record(
                    self.controller, document.control(key)
                )

    def update_entities(self, entities, targets, workspace):
        depths = self.controller.session.document.index.structure.depths
        for key in targets:
            if key not in entities:
                continue
            entity = entities[key]
            depth = depths[key]
            cache = (entity_key(entity, entities.get(entity.parent), workspace), depth)
            if self.keys.get(key) != cache:
                self.records[key] = scene_state.record(self.controller, entity, depth)
                self.keys[key] = cache

    def parents(self):
        document = self.controller.session.document
        selected = self.controller.selection
        key = parent_signature(document, selected)
        if key != self._parent_key:
            excluded = descendants(document.entities, selected) if selected else set()
            self._parents = [
                dict(id=e.id, name=e.name) for e in document.entities if e.id not in excluded
            ]
            self._parents.extend(mirror_parents(document, excluded))
            self._parent_key = key
        return self._parents

    def synchronize_selection(self):
        controller = self.controller
        records = self.records | controller.construction.records | controller.mirror_records
        records.update(controller.mesh_fit.records())
        controller.selection_view.objects.retain(records)
        self.selected.synchronize(selection_record(controller, records))
        if self.selection != tuple(controller.selection_view.objects.items):
            self.selection = tuple(controller.selection_view.objects.items)
            controller.selectionChanged.emit()


def mirror_parents(document, excluded):
    return [
        dict(id=v.id, name=document.entity(v.source).name + " · mirrored")
        for v in document.mirrors.instances.values()
        if v.source in document.index.entities and v.source not in excluded
    ]


def parent_signature(document, selected):
    return (
        selected,
        tuple((e.id, e.parent, e.name) for e in document.entities),
        tuple(document.mirrors.instances),
    )


def selection_record(controller, records):
    row = records.get(controller.selection, {})
    if not row:
        return {}
    if row.get("kind") == "IMPORTED_MESH":
        return row
    if row.get("mirror_source"):
        return dict(row, transformable=False, transform_reason="Mirrored instances are read-only.")
    session = controller.session
    if entity := session.document.index.entities.get(controller.selection):
        row = dict(row, anchors=scene_state.markers(session, entity))
    reason = object_reason(session.document.object(controller.selection))
    return dict(row, transformable=not reason, transform_reason=reason)


def initialize(controller):
    from .construction_projection import ConstructionProjection
    from .record_model import RecordModel

    controller.construction = ConstructionProjection(controller)
    controller.scene_projection = SceneProjection(controller)
    controller._render_rows = []
    controller.mirror_records = {}
    controller._mirror_projection_cache = {}
    controller.marker_model = RecordModel(controller, ("item",), "id")
    scene_state.picking_inputs(controller, [])


def refresh(controller):
    projection = controller.scene_projection
    previous = projection.view.value("rows")
    projection.synchronize()
    if previous != projection.view.value("rows"):
        controller.treeChanged.emit()
    publish(controller)
    controller.authoring.refresh()


def publish(controller):
    from .inspection_visibility import records
    originals = [*controller.rows, *surface_scene.records(controller)]
    rows = controller.scene_projection.render_records(originals)
    rows = drawing_context(controller, rows)
    rows = surface_scene.with_tissue_preview(controller, rows)
    rows.extend(auxiliary_rows(controller))
    rows = records(controller, rows)
    if rows != controller._render_rows:
        controller._render_rows = rows
        controller.render_model.publish(
            scene_state.render_rows(rows), surface_scene.resources(controller)
        )
    controller.construction.publish()
    scene_state.control_picking_inputs(controller)


def auxiliary_rows(controller):
    from . import skin_scene

    return [
        *surface_scene.preview_rows(controller),
        *skin_scene.rows(controller),
        *controller.drawing_tools.muscle.scene.rows(controller),
        *controller.mesh_fit.scene.rows(),
    ]


def render_record(row):
    names = ("id", "handle", "chunks", "matrix", "geometry_offset", "trs", "quaternion")
    names += ("visible", "pickable", "readonly", "opacity", "color", "asset", "anchors")
    names += ("surface_visible", "surface_pickable")
    return dict(
        {name: row[name] for name in names},
        geometry_asset=row.get("geometry_asset", ""),
        geometry_revision=row.get("geometry_revision", 0),
        context_dimmed=row.get("context_dimmed", row["readonly"]),
    )


def drawing_context(controller, rows):
    doc = controller.session.document
    guide = doc.guiding_surface
    fit = controller.mesh_fit.editing_draft
    key = fit.target.checkpoint if fit else guide.active
    visible = fit or controller.drawing_tools.uses_guide
    if not visible or not any(r.id == key for r in guide.layers):
        return rows
    return checkpoint_rows(doc, rows, key)


def checkpoint_rows(doc, rows, key):
    from anthroforge.core import guide_support
    from anthroforge.core.tissues import TissueVCP

    guide = doc.guiding_surface
    prefix = guide.layers[:guide.index(key)+1]
    bones = next(r for r in reversed(prefix) if r.enclosure)
    earlier = {r.id for r in prefix[:-1]}
    tissues = (o for o in doc.objects if isinstance(o, TissueVCP))
    hidden = {o.id for o in tissues if guide_support.support(doc, o) not in earlier}
    return [r for r in rows if visible_at_checkpoint(r["id"], doc, hidden, bones)]


def visible_at_checkpoint(key, doc, hidden, bones):
    from anthroforge.core.mirroring import source

    owner = source(key)
    if owner in hidden:
        return False
    return not bones.prefix or owner not in doc.index.entities or key in bones.sources
