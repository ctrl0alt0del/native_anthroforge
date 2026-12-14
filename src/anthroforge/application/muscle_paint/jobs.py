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
from . import brush, construction, fit, ribbon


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
    require_workspace(session, draft)


class OutsideWorkspace(ValueError):
    """An incoming run has contributors, all of them outside the focused workspace."""


def require_support(workspace, mesh, skin, faces):
    from anthroforge.core.mirroring import source

    from ..guide_correspondence import face_id, patch_contributors

    owners = patch_contributors(skin, [face_id(mesh, face) for face in faces])
    if owners and not set(workspace.members).intersection(map(source, owners)):
        raise OutsideWorkspace("The painted support is outside the focused workspace.")


def workspace_check(workspace, layer, document, resources):
    if not workspace.focused:
        return None
    stage = document.guiding_surface.layer(layer).stage
    mesh = resources.meshes[stage.asset].mesh
    return partial(require_support, workspace, mesh, resources.skin[stage.data])


def require_workspace(session, draft):
    check = workspace_check(session.workspace, draft.layer, session.document, session.resources)
    if check and draft.support:
        check(draft.support)


def stamp(service):
    session = service.session
    history = session.history
    stage = session.document.guiding_surface.drawing.stage
    return (session._editing.key, id(history.entries[history.cursor]), session.document.revision,
            stage.asset, stage.revision, service.active,
            service.current().revision, session.workspace)


def stroke_worker(service, arguments, preview=False):
    return partial(compute_stroke, service.current(), arguments, service.session.workspace,
                   preview=preview)


def compute_stroke(draft, arguments, workspace, payload, cancel, preview=False):
    _, resources = payload
    mesh = resources.meshes[draft.asset].mesh
    segments, mode, width, separate, clearance, index, view = arguments
    check = workspace_check(workspace, draft.layer, *payload)
    try:
        captured = brush.gesture(mesh, segments, mode, width, separate, clearance,
                                 view, cancel.handle, preview, validate=check)
    except OutsideWorkspace:
        if preview:
            return draft
        raise
    edit = brush.edit(mesh, draft, *captured, mode, index, cancel.handle)
    return edit if edit is draft else ribbon.attach(mesh, edit, cancel.handle)


def schedule(service, label, worker, publish, count):
    session, draft = service.session, service.current()
    if session.history.before is not None:
        raise ValueError("Finish the current gesture before painting.")
    require(session, draft)
    if service.pending():
        raise ValueError("Finish or cancel the pending Muscle Paint operation.")
    state = stamp(service)
    prepare = partial(capture, service, state)
    install = partial(commit, service, state, publish)
    task = Job(label, frozenset(), prepare, worker, install, kind="guide_paint")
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
    # Intermediate fits can move a shared rail that the chosen layout leaves intact.
    changed = {c.id for group in candidate.groups for c in group if c.id in draft.generated
               and c != session.document.object(c.id)}
    for key in changed:
        object_operations.editable(session, key)
    construction.check_shared(session.document, draft, changed)


def register(session, candidate, keys):
    for key in keys:
        asset = candidate.document.object(key).result.asset
        session.resources.paths[asset] = candidate.resources.paths[asset]
    output = candidate.surface.result.asset
    session.assets[output] = Asset(candidate.mesh, "generated", "", 1.0, False)


def unchanged(document, draft, candidate, findings):
    if not draft.membrane or draft.fitted != draft.revision:
        return False
    if tuple(use.curve for use in candidate.surface.curves) != draft.generated:
        return False
    same = all(document.object(k) == candidate.document.object(k) for k in draft.generated)
    return same and findings == draft.findings


def publish_fit(service, payload):
    candidate, findings = payload
    session, draft = service.session, service.current()
    if unchanged(session.document, draft, candidate, findings):
        return
    authorize(session, draft, candidate)
    surface = candidate.surface
    keys = tuple(u.curve for u in surface.curves)
    register(session, candidate, keys)
    result = candidate.document
    session.replace_document(objects=result.objects, junctions=result.junctions)
    updated = replace(draft, membrane=surface.id, generated=keys, findings=findings)
    service.put(replace(updated, fitted=draft.revision))
    if draft.membrane:
        dependent_tasks.changed(session, {Port(surface.id, "geometry")})


def generate(service, options):
    if service.preview.state is not None:
        raise ValueError("Finish the current stroke before fitting.")
    draft = service.current()
    if not draft.strokes:
        raise ValueError("Paint a direction first.")
    worker = partial(fit.fit, draft, options)
    publish = partial(publish_fit, service)
    return schedule(service, "Fit painted Membrane", worker, publish, len(draft.strokes))
