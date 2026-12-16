"""Own inputs for the lifetime of each calculation. Publish only into the initiating context."""

from dataclasses import replace
from functools import partial
from uuid import uuid4

from anthroforge.core.jobs import Job, ObsoleteInputs
from anthroforge.native.mesh import NativeCancellation

from . import checkpoint, controls, intake, placement, review
from .model import Draft


def import_file(engine, key, path, units, y_up, data, cancel):
    source = intake.intake(engine, path, units, y_up, cancel.handle)
    draft = Draft(str(uuid4()), source.name, key, source)
    if len(source.counts) > 1:
        return replace(draft, review="Choose which parts to fit. The largest is selected.")
    try:
        return prepare(engine, draft, key, (0,), False, data, cancel)
    except ValueError as exc:
        return replace(draft, review=str(exc))


def prepare(engine, draft, key, parts, repair, data, cancel):
    rig = controls.build(engine, draft.source, parts, repair, cancel.handle)
    guide = checkpoint.surface(data[1], key)
    pose = placement.initial(guide, rig)
    reset = replace(draft, target=key, rig=rig, pose=pose, parts=parts, selected=(), result=(),
                    review="", marks=(), disabled=())
    return checkpoint.remember(*data, reset)


def recover(draft, key, data, cancel):
    return checkpoint.recover(*data, draft, key)


def outline(draft, data, cancel):
    return review.preview(*data, draft, cancel)


def submit(service, label, key, draft, worker):
    s = service.session
    service.cancel()
    context = s._editing
    owned = s.document, s.resources.snapshot()
    job = Job(label, frozenset(), lambda _: owned, worker,
              lambda value: publish(service, context, job.id, draft, value), kind="guide_paint", writes=False)
    job.cancel = NativeCancellation(s.engine)
    job.inputs_key = lambda doc: revision(doc, key.checkpoint)
    job.accepted_inputs_key = revision(s.document, key.checkpoint)
    service.job = job.id
    s.scheduler.submit(job)
    return job.id


def revision(document, key):
    for row in document.guiding_surface.layers:
        if row.id == key:
            return row.stage.asset, row.stage.revision
    return None


def publish(service, context, token, before, result):
    s = service.session
    if s._editing is not context or token != service.job or not checkpoint.current(s, result):
        raise ObsoleteInputs("Mesh placement or checkpoint changed.")
    if before is not None and before not in service.drafts:
        raise ObsoleteInputs("This fit was edited or removed.")
    s.begin()
    try:
        service.replace(before, result)
        s.commit()
    except Exception:
        if s.history.before is not None:
            s.cancel()
        raise
    service.published = result.id


def request(service, path, units=.001, y_up=False, checkpoint_id=""):
    key = checkpoint.target(service.session, checkpoint_id)
    worker = partial(import_file, service.session.engine, key, path, units, y_up)
    return submit(service, "Read mesh", key, None, worker)
