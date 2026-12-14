"""A painting list belongs to one editing context and its shared undo history."""

from dataclasses import replace
from functools import partial

from anthroforge.core.jobs import TERMINAL

from ..operations import require_name
from ..service_lifecycle import Event, Service
from . import jobs, lifetime, ribbon
from .model import Draft, Options
from .preview import Preview


def attach(session):
    service = MusclePaint(session)
    session.muscle_paint = service
    return Service("muscle_paint", (
        (Event.DOCUMENT_CHANGED, service.changed),
        (Event.HISTORY_BEGIN, service.navigating),
        (Event.GESTURE_COMMITTED, service.committed),
        (Event.HISTORY_RESTORED, service.restored),
        (Event.GESTURE_CANCELING, service.navigating),
        (Event.INTERACTION_CANCEL, service.cancel),
        (Event.CLOSE, service.cancel),
    ))


class MusclePaint:
    def __init__(self, session):
        self.session = session
        self.previous = session.document
        self.active = self.job = ""
        self.restoring = self.publishing = False
        self.ended = set()
        self.preview = Preview(self)

    @property
    def drafts(self):
        return self.session.history.paintings

    def store(self, paintings):
        history = self.session.history
        history.paintings = paintings
        if history.before is None:
            history.entries[history.cursor].paintings = paintings

    def current(self):
        for draft in self.drafts:
            if draft.id == self.active:
                return draft
        raise ValueError("Choose or start a Muscle Paint painting.")

    def put(self, draft):
        jobs.require_workspace(self.session, draft)
        self.store(tuple(draft if p.id == draft.id else p for p in self.drafts))

    def new(self, name="Muscle", layer=""):
        guide = self.session.document.guiding_surface
        draft = Draft(require_name(name), layer or guide.active, guide.drawing.stage.asset)
        jobs.require(self.session, draft)
        self.cancel()
        self.store((*self.drafts, draft))
        self.active = draft.id
        return self.active

    def select(self, painting="", membrane=""):
        for p in self.drafts:
            if p.id == painting or (membrane and p.membrane == membrane):
                self.cancel()
                if p.layer != self.session.document.guiding_surface.active:
                    self.session.command("guide.layer.select", layer=p.layer)
                self.active = p.id
                return p.id
        raise ValueError("Choose an available painting in this document.")

    def discard(self):
        key = self.current().id
        self.cancel()
        self.ended.add(key)
        self.store(tuple(p for p in self.drafts if p.id != key))
        self.active = ""

    def navigating(self, direction=0):
        self.preview.clear()
        self.restoring = True

    def committed(self):
        from anthroforge.core.tissues import TissueVCP

        history = self.session.history
        if not history.cursor:
            return
        earlier = history.entries[history.cursor - 1].paintings
        if earlier and len(earlier) > len(self.drafts):
            created = {o.source for o in self.session.document.objects if isinstance(o, TissueVCP)}
            self.ended.update(p.id for p in earlier if p.membrane in created)

    def restored(self):
        self.restoring = False
        self.previous = self.session.document
        self.store(tuple(p for p in self.drafts if p.id not in self.ended))
        self.resume()

    def resume(self):
        layer = self.session.document.guiding_surface.active
        keys = [p.id for p in self.drafts if p.layer == layer]
        if self.active not in keys:
            self.active = keys[-1] if keys else ""

    def changed(self):
        before, self.previous = self.previous, self.session.document
        if self.restoring or self.publishing or not self.drafts:
            return
        if self.previous.guiding_surface.active != before.guiding_surface.active:
            self.cancel()
        retained = (lifetime.retained(self.session, before, p) for p in self.drafts)
        self.store(tuple(p for p in retained if p))
        self.resume()

    def task(self):
        return self.session.scheduler.registry.by_id.get(self.job)

    def pending(self):
        task = self.task()
        return bool(task and task.state not in TERMINAL)

    def cancel(self):
        self.preview.clear()
        if self.pending():
            self.session.scheduler.cancel_job(self.job, obsolete=True)
        self.job = ""

    def display(self):
        if not self.active:
            return None
        if self.preview.ribbon and (self.preview.state is not None or self.pending()):
            return self.preview.ribbon
        return self.current().ribbon

    def stroke(self, points=None, segments=None, mode="directional", width=0.03, separate=False,
               clearance=0., index=0, view=None, layer="", revision=None):
        draft = self.current()
        if layer and layer != draft.layer:
            raise ValueError("A painting cannot mix guide layers.")
        stage = self.session.document.guiding_surface.drawing.stage
        if revision is not None and revision != stage.revision:
            raise ValueError("The drawing layer changed. Redraw the stroke.")
        self.preview.clear(retain=True)
        arguments = inputs(self.session, segments if segments is not None else [points], mode,
                           width, separate, clearance, index, view)
        worker = partial(jobs.compute_stroke, draft, arguments)
        count = sum(map(len, arguments[0]))
        return jobs.schedule(self, "Paint muscle stroke", worker, self.put, count)

    def root(self, index, choice):
        draft = self.current()
        jobs.require(self.session, draft)
        if not any(r["index"] == index and r["choice"] == choice for r in roots(draft)):
            raise ValueError("Select a highlighted root.")
        self.cancel()
        strokes = list(draft.strokes)
        if strokes[index].root != choice:
            strokes[index] = replace(strokes[index], root=choice)
            edit = replace(draft, strokes=tuple(strokes), revision=draft.revision + 1, findings=())
            self.put(ribbon.attach(self.session.assets[edit.asset].mesh, edit))

    def generate(self, **options):
        if self.current().membrane:
            raise ValueError("Use Update Membrane for this painting.")
        return jobs.generate(self, Options(**options))

    def update(self, **options):
        if not self.current().membrane:
            raise ValueError("Generate the Membrane first.")
        return jobs.generate(self, Options(**options))

    def inspect(self):
        draft = self.current()
        strokes = [dict(index=i, mode=s.mode, points=s.points, widths=s.widths,
                        clearance=s.clearance, flow=s.flow, root=s.root, separate=s.separate)
                   for i, s in enumerate(draft.strokes)]
        return dict(name=draft.name, layer=draft.layer, revision=draft.revision,
                    generated=draft.generated, strokes=strokes, **proposal(draft))

    def status(self):
        task = self.task()
        guide = self.session.document.guiding_surface
        paintings = [dict(id=p.id, name=p.name, layer=p.layer, number=guide.index(p.layer),
                          membrane=p.membrane, strokes=len(p.strokes)) for p in self.drafts]
        draft = next((p for p in self.drafts if p.id == self.active), None)
        return dict(paintings=paintings, active=self.active, job=self.job, pending=self.pending(),
                    state=task.state if task else "idle", error=task.error if task else "",
                    membrane=draft.membrane if draft else "",
                    findings=list(draft.findings) if draft else [],
                    count=len(draft.generated) if draft else 0, roots=roots(draft) if draft else [],
                    changed=bool(draft and draft.revision != draft.fitted))


def inputs(session, segments, mode, width, separate, clearance, index, view):
    frozen = tuple(tuple(tuple(p) for p in row) for row in segments)
    return frozen, mode, width, separate, clearance, index, capture_view(session, view)


def proposal(draft):
    result = draft.ribbon
    if not result:
        return dict(correction="", parts=[])
    parts = [dict(stroke=p.index, edges=p.edges.tolist(), direction=p.flow.tolist(),
                  interval=p.interval) for p in result.parts]
    return dict(correction=result.correction, parts=parts)


def obstacle(session, key):
    from .. import surface_providers

    if isinstance(key, str):
        provider = surface_providers.snapshot(session.engine, session.document, session.assets, key)
        return provider.resource.mesh, provider.frame
    mesh, matrix = key
    return mesh, tuple(matrix)


def capture_view(session, view):
    if not view:
        return None
    occluders = tuple(obstacle(session, key) for key in view.get("occluders", ()))
    return dict(eye=tuple(view["eye"]), perspective=view.get("perspective", True),
                direction=tuple(view.get("direction", ())), occluders=occluders)


def roots(draft):
    if not draft.ribbon:
        return []
    return [dict(index=i, choice=n, selected=selected, position=list(point))
            for i, n, selected, point in draft.ribbon.roots]
