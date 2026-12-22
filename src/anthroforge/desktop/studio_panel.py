"""Presentation state and owned native draw handles for the modal Studio."""
from copy import deepcopy

import igl
import numpy as np
from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtQml import QJSValue

from anthroforge.application import guide_layers, membrane_attachments
from anthroforge.application.mesh_fit import intake, placement
from anthroforge.application.studio import support
from anthroforge.core.membranes import DirectMembrane


def checkpoints(session):
    rows = session.document.guiding_surface.layers
    return [dict(id=r.id, label=guide_layers.label(session.document, r))
            for r in rows if guide_layers.current(session.document, session.resources, r.id)]


def outlines(session, layer):
    return [dict(id=o.id, label=o.name) for o in session.document.objects
            if isinstance(o, DirectMembrane) and o.support_layer == layer and o.result.status == 'ready']


def sources(session, layer):
    doc = session.document
    rows = doc.guiding_surface.layers[:doc.guiding_surface.index(layer)+1]
    row = next(r for r in reversed(rows) if r.enclosure)
    names = {e.id: e.name for e in doc.entities}
    return sorted([dict(id=k, label=support.label(names, k)) for k in row.sources],
                  key=lambda r:r['label'].casefold())


def surfaces(draft, state, original):
    if 'reference' in state:
        yield 'Reference', state['reference']
    elif draft.pose and not original:
        data = placement.fitted(draft.rig, draft.pose)
        yield 'Reference', (data.v*1000, data.f)
    else:
        ids = np.isin(draft.source.labels, draft.parts)
        yield 'Reference', (draft.source.full.v*1000, draft.source.full.f[ids])
    if 'regions' in state:
        yield 'Footprint', state['regions'][0]
    if 'fit' in state:
        yield 'Base', (state['fit']['b'], state['fit']['f'])
    if 'material' in state:
        yield 'Tissue', state.get('shell', state['material']['shell'])


def overlay(state):
    field = state['preview'].surface.attachments if 'preview' in state else None
    if not field or 'shell' not in state:
        return {}
    v, f = state['shell'][0][:len(state['fit']['a'])]/1000, state['fit']['f']
    mask, axes = membrane_attachments.transported(field, v, f)
    centers = v[f[mask]].mean(1)
    spacing = np.linalg.norm(np.ptp(v, axis=0))*.028
    ids = np.unique(np.round(centers/spacing/1.9), axis=0, return_index=True)[1]
    arrows = np.stack((centers[ids], centers[ids]+axes[ids]*spacing), axis=1)
    spans = [[v[list(p.origin)].tolist(),v[list(p.insertion)].tolist()] for p in field.pairs]
    return dict(arrows=arrows.tolist(), spans=spans, dividers=[v[list(d)].tolist() for d in field.dividers])


def camera(state):
    if "regions" not in state:
        return {}
    v, f = state["regions"][0]
    a, b, c = v[f].transpose(1, 0, 2)
    x, y, _ = np.cross(b-a, c-a).sum(0)
    return dict(angle=float(np.degrees(np.arctan2(x, -y))))


def controls(draft, original):
    if not draft.rig or not draft.pose:
        return []
    if original:
        return draft.rig.nodes.tolist()
    if draft.pose.docked is not None:
        return draft.pose.docked.tolist()
    return placement.placed(draft.pose, draft.rig.nodes).tolist()


def scene(session, draft, state, stage, original):
    meshes, rows = {}, []
    for name, (v, f) in surfaces(draft, state, original):
        meshes[name] = intake.triangles(session.engine, v/1000, f)
    key = state['preview'].guide if 'preview' in state else draft.target.asset
    meshes['Guide'] = state.get('guide') or stage.assets[key].mesh
    for role, mesh in meshes.items():
        rows.extend(dict(role=role, handle=mesh.handle, chunk=i) for i in range(mesh.counts[4]))
    ref = meshes['Reference']
    points = ref.array(0)[np.unique(ref.array(3))]
    middle = (points.min(0)+points.max(0))/2
    size = np.linalg.norm(np.ptp(points, axis=0))
    return meshes, dict(meshes=rows, center=middle.tolist(), size=float(size), nodes=controls(draft,original),
                        **overlay(state), **camera(state))


class StudioPanel(QObject):
    changed = Signal()
    visibility = Signal()
    rendered = Signal()

    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        self.shown = False
        self.history = [{}]
        self.cursor = 0
        self.current = self.old = {}
        self.drawing = {}
        self.stamp = self.snapshot = None
        self.message = ""

    @property
    def session(self):
        return self.panel.session

    @Property(bool, notify=visibility)
    def opened(self):
        return self.shown

    @Slot(bool)
    def show(self, value):
        if value and not self.panel.active:
            return
        self.shown = value
        self.history, self.cursor = [{}], 0
        self.stamp = self.snapshot = None
        self.message = ""
        if value:
            self.refresh()
        else:
            self.session.command('studio.close')
            self.old, self.current, self.drawing = self.current, {}, {}
        self.visibility.emit()

    def refresh(self):
        draft = self.panel.active
        if not self.shown or not draft:
            return
        studio = self.session.studio
        job = self.session.scheduler.registry.by_id.get(studio.job)
        stamp = draft, studio.published, studio.job, job.state if job else "", self.cursor
        if stamp != self.stamp:
            self.stamp = stamp
            self.rebuild(draft, studio)
            self.changed.emit()

    def rebuild(self, draft, studio):
        valid = studio.history and studio.draft is draft and studio.current()
        _, state, stage = studio.history[-1] if valid else (None, {}, self.session)
        original = self.history[self.cursor].get('original', False)
        key = draft, id(state) if valid else 0, original
        if key == self.snapshot:
            return
        self.snapshot = key
        self.old = self.current
        self.current, self.drawing = scene(self.session, draft, state, stage, original)
        self.rendered.emit()

    @Property("QVariantMap", notify=rendered)
    def sceneData(self):
        return self.drawing

    @Slot(str, result="QVariantList")
    def contributors(self, checkpoint):
        return sources(self.session, checkpoint)

    @Slot(result="QVariantMap")
    def fillStatus(self):
        return self.session.studio.status()

    @Property("QVariantMap", notify=changed)
    def state(self):
        if not self.panel.active or not self.shown:
            return {}
        draft = self.panel.active
        s = self.session.studio
        status = s.status()
        options = self.history[self.cursor]
        status.update(valid=status['valid'] and s.options == options and draft is s.draft)
        layer = draft.target.checkpoint
        return status | dict(options=options, canUndo=self.cursor > 0,
                             canRedo=self.cursor+1 < len(self.history), message=self.message,
                             checkpoints=checkpoints(self.session), saved=outlines(self.session, layer),
                             sources=sources(self.session, layer))

    @Slot(str, "QVariant")
    def change(self, key, value):
        if isinstance(value, QJSValue):
            value = value.toVariant()
        updated = dict(self.history[self.cursor], **{key: deepcopy(value)})
        if updated == self.history[self.cursor]:
            return
        self.history[self.cursor+1:] = [updated]
        self.cursor += 1
        self.refresh()

    @Slot(int)
    def move(self, delta):
        self.cursor = max(0, min(self.cursor+delta, len(self.history)-1))
        self.refresh()

    @Slot(str)
    def run(self, step):
        self.message = ""
        if step == "cancel":
            self.session.command("studio.cancel")
        elif step == "create":
            self.create()
        else:
            args = dict(mesh=self.panel.active.id, step=step, options=self.history[self.cursor])
            if not self.panel.controller.run("studio.run", args):
                self.message = self.panel.controller.message
        self.refresh()
        self.changed.emit()

    def create(self):
        key = self.panel.controller.run("studio.create", dict(token=self.session.studio.job))
        if not key:
            self.message = self.panel.controller.message
            return
        self.show(False)
        self.panel.controller.selection_view.select(key)

    @Slot(str, "QVariantList", result=int)
    def nearest(self, role, point):
        mesh = self.current.get(role)
        if not mesh:
            return -1
        ids = igl.boundary_loop(mesh.array(3)) if role == 'Footprint' else np.arange(mesh.counts[0])
        return int(ids[np.linalg.norm(mesh.array(0)[ids]-point, axis=1).argmin()])

    @Slot("QVariantList", result=int)
    def rim(self, point):
        mesh = self.current['Footprint']
        rim = igl.boundary_loop(mesh.array(3).astype(np.int64))
        return int(np.linalg.norm(mesh.array(0)[rim]-point, axis=1).argmin())
