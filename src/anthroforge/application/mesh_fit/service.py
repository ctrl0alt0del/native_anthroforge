"""Session-only mesh objects share application transactions without entering the project."""

from dataclasses import replace
from functools import partial
from uuid import uuid4

from ..service_lifecycle import Event, Service
from . import checkpoint, editing, jobs, review


def attach(session):
    service = MeshFit(session)
    session.mesh_fit = service
    return Service("mesh_fit", (
        (Event.HISTORY_BEGIN, service.cancel),
        (Event.INTERACTION_CANCEL, service.cancel),
        (Event.CLOSE, service.cancel),
    ))


def unfinished(session):
    return sum(len(state.values["history"].imports) for state in session.contexts.states.values())


class MeshFit:
    def __init__(self, session):
        self.session = session
        self.job = self.published = self.job_owner = ""
        self.choices = {}

    @property
    def drafts(self):
        return self.session.history.imports

    def get(self, mesh):
        for item in self.drafts:
            if item.id == mesh:
                return item
        raise ValueError("Select an imported mesh.")

    def replace(self, old, new):
        if old and (not new or new.rig is not old.rig or new.source is not old.source):
            self.choices.pop(old.id, None)
        if old is None:
            rows = (*self.drafts, new)
        else:
            rows = tuple(new if d is old else d for d in self.drafts)
        self.session.history.imports = tuple(d for d in rows if d is not None)

    def cancel(self, *_):
        if self.job in self.session.scheduler.registry.active:
            self.session.scheduler.cancel_job(self.job, obsolete=True)
        self.job = self.job_owner = ""

    def status(self):
        job = self.session.scheduler.registry.by_id.get(self.job)
        return dict(token=self.job, owner=self.job_owner, busy=bool(job and job.active),
                    label=job.label if job else "",
                    error=job.error if job else "", state=job.state if job else "idle",
                    published=self.published,
                    meshes=[describe(self.session, d) for d in self.drafts])

    def load(self, path, units=.001, y_up=False, checkpoint=""):
        return jobs.request(self, path, units, y_up, checkpoint)

    def source_options(self, draft):
        current = draft.parts, draft.repair
        parts, repair = self.choices.get(draft.id, current)
        return dict(chosen_parts=list(parts), repair=repair, applied_repair=draft.repair,
                    source_pending=(parts, repair) != current)

    def choose(self, mesh, parts, repair=False):
        draft = self.get(mesh)
        parts = tuple(parts)
        if type(repair) is not bool or any(type(i) is not int for i in parts):
            raise ValueError("Choose valid source parts and a repair option.")
        count = len(draft.source.counts)
        if len(set(parts)) != len(parts) or any(i < 0 or i >= count for i in parts):
            raise ValueError("Choose available parts once each.")
        if self.job_owner == mesh:
            self.cancel()
        self.choices[mesh] = parts, repair
        return self.source_options(draft)

    def require_applied(self, draft):
        if self.source_options(draft)["source_pending"]:
            raise ValueError("Apply or revert changes to source parts and repair first.")
        if self.job_owner == draft.id and self.job in self.session.scheduler.registry.active:
            raise ValueError("Wait for the current mesh operation or cancel it first.")

    def prepare(self, mesh, parts=(0,), repair=False, checkpoint_id=""):
        draft = self.get(mesh)
        self.choose(mesh, parts, repair)
        key = checkpoint.target(self.session, checkpoint_id or draft.target.checkpoint)
        worker = partial(jobs.prepare, self.session.engine, draft, key, tuple(parts), repair)
        return jobs.submit(self, "Prepare controls", key, draft, worker)

    def recover(self, mesh):
        draft = self.get(mesh)
        key = checkpoint.successor(self.session, draft.target)
        return jobs.submit(self, "Recover placement", key, draft, partial(jobs.recover, draft, key))

    def preview(self, mesh):
        draft = self.get(mesh)
        self.require_applied(draft)
        checkpoint.require(self.session, draft)
        if draft.pose is None or draft.pose.docked is None:
            raise ValueError("Dock the mesh before finding its outline.")
        return jobs.submit(self, "Find outline", draft.target, draft, partial(jobs.outline, draft))

    def edit(self, mesh, action, **args):
        draft = self.get(mesh)
        if action == "duplicate":
            clone = replace(draft, id=str(uuid4()), name=draft.name + " copy")
            self.replace(None, clone)
            return clone.id
        changed = None if action == "delete" else editing.edit(self.session, draft, action, **args)
        self.replace(draft, changed)
        return mesh

    def approve(self, mesh):
        draft = self.get(mesh)
        self.require_applied(draft)
        created = review.create(self.session, draft)
        self.replace(draft, None)
        return created


def candidate(item):
    r = item.region
    return dict(area=r.area, loops=len(r.rows), points=sum(map(len, r.rows)),
                warnings=list(r.warnings),
                faces=item.preview.mesh.counts[3] if item.preview else 0, error=item.error)


def describe(session, draft):
    pose, rig = draft.pose, draft.rig
    return dict(id=draft.id, name=draft.name, visible=draft.visible, target=draft.target.checkpoint,
                current=checkpoint.current(session, draft), counts=list(draft.source.counts),
                removed=draft.source.removed, parts=list(draft.parts),
                filled=rig.filled if rig else 0, mirror=draft.mirror,
                ready=bool(rig), docked=pose is not None and pose.docked is not None,
                scale=pose.scale if pose else 1., level=draft.level, review=draft.review,
                controls=len(rig.nodes) if rig else 0, disabled=list(draft.disabled),
                branches=len(rig.lines) if rig else 0, corrections=len(draft.marks),
                regions=[candidate(p) for p in draft.result], selected=list(draft.selected),
                **session.mesh_fit.source_options(draft))
