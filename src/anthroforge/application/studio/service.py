"""One context-local Studio draft. No provisional geometry enters project resources."""
from copy import deepcopy
from dataclasses import replace

import numpy as np

from anthroforge.core.jobs import Job, ObsoleteInputs
from anthroforge.core.results import Port
from anthroforge.native.mesh import NativeCancellation

from ..mesh_fit import checkpoint
from ..mesh_fit.model import Pose
from ..service_lifecycle import Event, Service
from . import fill, transaction, workflow


def attach(session):
    session.studio = Studio(session)
    return Service("studio", (
        (Event.HISTORY_BEGIN, session.studio.cancel),
        (Event.INTERACTION_CANCEL, session.studio.cancel),
        (Event.CLOSE, session.studio.close),
    ))


def original_pose(draft):
    if draft.rig is None:
        raise ValueError('Prepare the selected component first.')
    pose = Pose(np.zeros(3), np.zeros(3), np.zeros(3), np.eye(3), docked=draft.rig.nodes)
    return replace(draft, pose=pose, result=(), selected=(), marks=(), review='')


def execute(payload, cancel):
    if payload[1] is None:
        stage, _, options, *_ = payload
        state = fill.drawing(stage, cancel, **options)
        return [(options, state, stage)]
    return workflow.calculate(*payload, cancel)


def compact(state):
    preview, data = state.get('preview'), state.get('material')
    result = dict(vertices=preview.mesh.counts[0] if preview else 0, recovered=state.get("recovered", []),
                  presets=[[r.mode, r.index, float(r.rmse)] for r in state.get('pool', ())],
                  warnings=state.get('warnings', []), working_faces=state.get('working_faces', 0),
                  changes=state.get('interval_changes', 0), reduction=state.get('reduction', []))
    if data:
        result.update(mode=data['law'].mode, preset=data['preset'], p95=data['p95'],
                      lift=data.get('clearance_mm', 0))
    return result


def publish(session, stage, key, draft):
    doc = stage.document
    fields = ('objects', 'mirror_rules', 'guiding_surface', 'skin')
    needed = stage.resources.selected(doc)
    for kind in needed.__dataclass_fields__:
        destination = getattr(session.resources, kind)
        additions = {k: v for k, v in getattr(needed, kind).items() if k not in destination}
        destination.update(additions)
    session.replace_document(accepted_outputs=frozenset([Port(key, "final")] if draft else []),
                             **{name: getattr(doc, name) for name in fields})
    if draft:
        session.mesh_fit.replace(draft, None)


class Studio:
    def __init__(self, session):
        self.session = session
        self.job = self.published = ''
        self.draft = self.before = None
        self.options = {}
        self.history = []
        self.recipes = {}

    def cancel(self, *_):
        if self.job in self.session.scheduler.registry.active:
            self.session.scheduler.cancel_job(self.job, obsolete=True)
        self.job = self.published = ''

    def close(self, *_):
        self.cancel()
        self.history.clear()
        self.draft = self.before = None
        self.options = {}

    def current(self):
        linked = self.draft is None or any(self.draft is d for d in self.session.mesh_fit.drafts)
        return self.session.document is self.before and linked

    def support(self, checkpoint, config):
        self.close()
        self.before = self.session.document
        self.options = dict(checkpoint=checkpoint, config=deepcopy(config))
        return self.submit('fill', None)

    def accept_fill(self, token):
        if self.draft or token != self.job or not self.status()['valid']:
            raise ValueError("Review this Fill Region on the current checkpoint first.")
        _, state, stage = self.history[-1]
        publish(self.session, stage, state['key'], None)
        self.close()
        return state['key']

    def run(self, mesh, step="review", options=None):
        s = self.session
        draft = s.mesh_fit.get(mesh)
        s.mesh_fit.require_applied(draft)
        checkpoint.require(s, draft)
        if step not in workflow.STEPS:
            raise ValueError("Choose a Studio step.")
        self.cancel()
        opts = deepcopy(options or {})
        reuse = draft is self.draft and self.current()
        if not reuse or self.options.get('original') != opts.get('original'):
            self.history = []
        self.before, self.draft, self.options = s.document, draft, opts
        return self.submit(step, original_pose(draft) if opts.get('original') else draft)

    def submit(self, step, draft):
        s = self.session
        stage = transaction.Candidate(s.engine, self.before, s.resources, self.recipes)
        payload = stage, draft, self.options, step, list(self.history)
        job = Job("VCP Studio · "+step, frozenset(), lambda _: payload, execute,
                  lambda value: self.receive(job.id, value), kind="guide_paint", writes=False)
        job.cancel = NativeCancellation(s.engine)
        job.inputs_key = lambda doc: id(doc)
        job.accepted_inputs_key = id(self.before)
        self.job = job.id
        s.scheduler.submit(job)
        return job.id

    def receive(self, token, history):
        if token != self.job or not self.current():
            raise ObsoleteInputs("The draft or project changed during calculation.")
        self.history, self.published = history, token

    def status(self):
        job = self.session.scheduler.registry.by_id.get(self.job)
        state = self.history[-1][1] if self.history else {}
        ready = self.published and self.published == self.job and self.current()
        return dict(mesh=self.draft.id if self.draft else "", busy=bool(job and job.active),
                    step=state.get('step') or (workflow.STEPS[len(self.history)-1] if self.history else ""),
                    token=self.job, error=job.error if job else "", published=self.published,
                    valid=bool(ready and state.get('accepted')), **compact(state))

    def create(self, token):
        if not self.draft or token != self.job or not self.status()['valid']:
            raise ValueError("Run Review on this exact draft and checkpoint first.")
        _, state, stage = self.history[-1]
        key = state['key']
        publish(self.session, stage, key, self.draft)
        item = stage.document.object(key)
        self.recipes[key] = (self.draft, self.options, item, stage.document.object(item.source))
        self.close()
        return key
