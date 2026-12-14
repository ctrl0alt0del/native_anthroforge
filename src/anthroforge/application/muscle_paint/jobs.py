"""Immutable, revision-bound jobs. Only successful publication opens an undo step."""

from dataclasses import replace
from functools import partial

from anthroforge.core.jobs import Job, ObsoleteInputs
from anthroforge.core.results import Port
from anthroforge.core.scheduling import Workload
from anthroforge.native.mesh import NativeCancellation

from .. import (
    construction_policy,
    dependent_tasks,
    guide_landmarks,
    guide_layers,
    object_operations,
)
from ..assets import Asset
from ..edit_admission import save_blocks_edits
from . import brush, construction, fit


def require(session, draft):
    guide = session.document.guiding_surface
    if draft.layer != guide.active:
        raise ValueError(f"Select drawing layer {guide.index(draft.layer)} to resume {draft.name}.")
    if save_blocks_edits(session):
        raise ValueError("Wait for saving to complete before painting.")
    guide_layers.require_hit(session, draft.layer)
    asset, _ = guide_landmarks.mesh(session.document, session.resources, draft.layer)
    if draft.asset != asset:
        raise ValueError("The painting needs its current guide. Rebuild the drawing layer.")
    if draft.membrane:
        object_operations.editable(session, draft.membrane)


def stamp(service):
    session = service.session
    history = session.history
    stage = session.document.guiding_surface.drawing.stage
    return (session._editing.key, id(history.entries[history.cursor]), session.document.revision,
            stage.asset, stage.revision, service.active, service.current().revision, session.workspace)


def compute_stroke(draft, arguments, payload, cancel):
    _, resources = payload
    mesh = resources.meshes[draft.asset].mesh
    segments, mode, width, separate, clearance, index, view = arguments
    captured = brush.gesture(mesh, segments, mode, width, separate, clearance, view, cancel.handle)
    return brush.edit(draft, *captured, mode, index)


def schedule(service, label, worker, publish, count):
    session, draft = service.session, service.current()
    if session.history.before is not None:
        raise ValueError("Finish the current gesture before painting.")
    require(session, draft)
    if service.pending():
        raise ValueError("Finish or cancel the pending Muscle Paint operation.")
    state = stamp(service)
    prepare = partial(capture, service, state)
    task = Job(label, frozenset(), prepare, worker, partial(commit, service, state, publish), kind="guide_paint")
    task.cancel = NativeCancellation(session.engine)
    task.workload = lambda _: Workload(candidates=count)
    service.job = task.id
    return session.scheduler.submit(task)


def capture(service, state, doc):
    verify(service, state)
    return doc, service.session.resources.snapshot()


def verify(service, state):
    if not service.active or state != stamp(service):
        raise ObsoleteInputs("The painting or its inputs changed. Retry on the current guide.")
    require(service.session, service.current())


def commit(service, state, publish, value):
    verify(service, state)
    session = service.session
    session.begin()
    service.publishing = True
    try:
        publish(value)
        session.commit()
    except Exception:
        if session.history.before is not None:
            session.cancel()
        raise
    finally:
        service.publishing = False


def authorize(session, draft, candidate):
    construction.require_cleanup(session, candidate)
    if not draft.membrane:
        return
    construction_policy.require_topology_edit(session.document, draft.membrane)
    changed = {c.id for group in candidate.groups for c in group if c.id in draft.generated
               and c != session.document.object(c.id)}
    for key in changed:
        object_operations.editable(session, key)
    construction.check_shared(session.document, draft, changed)


def publish_fit(service, payload):
    candidate, findings = payload
    session, draft = service.session, service.current()
    authorize(session, draft, candidate)
    surface = candidate.surface
    keys = tuple(u.curve for u in surface.curves)
    for key in keys:
        asset = candidate.document.object(key).result.asset
        session.resources.paths[asset] = candidate.resources.paths[asset]
    session.assets[surface.result.asset] = Asset(candidate.mesh, "generated", "", 1.0, False)
    session.replace_document(objects=candidate.document.objects, junctions=candidate.document.junctions)
    service.put(replace(draft, membrane=surface.id, generated=keys, findings=findings, fitted=draft.revision))
    if draft.membrane:
        dependent_tasks.changed(session, {Port(surface.id, "geometry")})


def generate(service, options):
    draft = service.current()
    if not draft.strokes:
        raise ValueError("Paint a direction first.")
    worker = partial(fit.fit, draft, options)
    return schedule(service, "Fit painted Membrane", worker, partial(publish_fit, service), len(draft.strokes))
