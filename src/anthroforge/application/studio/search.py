"""Try current supports in construction order and retain the first valid automatic outline."""
from dataclasses import replace
from functools import partial

from .. import guide_layers
from ..mesh_fit import checkpoint, jobs, placement, review
from ..mesh_fit.model import Target
from . import calibration, service, transaction, workflow


def targets(doc, resources):
    for i, row in enumerate(doc.guiding_surface.layers):
        if not guide_layers.current(doc, resources, row.id) or guide_layers.pending_removal(doc, row.id):
            break
        key = Target(row.id, row.stage.asset, row.stage.revision, checkpoint.construction(row))
        yield f"{i} · {guide_layers.label(doc,row)}", key


def placed(draft, target, resources, original):
    guide = checkpoint.surface(resources, target)
    trial = replace(draft, target=target, result=(), selected=(), marks=(), contacts=(), review="")
    if original:
        return service.original_pose(trial)
    initial = placement.initial(guide, draft.rig)
    return replace(trial,pose=placement.dock(guide,draft.rig,initial))


def first(engine, draft, original, data, cancel):
    failed = []
    for label, target in targets(*data):
        calibration.check(cancel)
        try:
            trial = placed(draft, target, data[1], original)
            result = review.preview(*data, trial, cancel)
            transaction.automatic(result)
            workflow.reference(engine, result)
            note = f"First single outline at {label}. Review the placement before fitting."
            return replace(result, review=note)
        except ValueError as error:
            failed.append(f"{label} · {error}")
    raise ValueError("No current checkpoint yielded a single outline. " + " ".join(failed))


def suggest(session, mesh, original=False):
    fit = session.mesh_fit
    draft = fit.get(mesh)
    fit.require_applied(draft)
    if not draft.rig or len(draft.parts) != 1:
        raise ValueError("Prepare one part before searching for support.")
    worker = partial(first, session.engine, draft, original)
    return jobs.submit(fit, "Find earliest single outline", draft.target, draft, worker)
