"""Native Studio pipeline. Keep expensive construction separate from preview and audit."""

from dataclasses import replace

import igl
import numpy as np

from anthroforge.core.membrane_shape import Band, Morphology
from anthroforge.native import triangle_material

from .. import membrane_attachments, membrane_faces
from ..mesh_fit import controls, intake, placement, review
from ..mesh_fit.model import Surface
from . import (
    audit,
    calibration,
    clearance,
    directional,
    fill,
    geometry,
    painting,
    quality,
    transaction,
)


def reference(engine, draft):
    if len(draft.parts) != 1 or draft.pose is None or draft.pose.docked is None:
        raise ValueError("Choose one component and dock its controls or retain the imported pose.")
    mesh = Surface.read(intake.selected(engine, draft.source, draft.parts[0]))
    pose, nodes = draft.pose, draft.rig.nodes
    v = placement.placed(pose, mesh.v)
    delta = pose.docked-placement.placed(pose, nodes)
    if np.any(delta):
        v += controls.weights(mesh.v, mesh.f, nodes) @ delta
    if not np.isfinite(v).all() or quality.crossings(v*1000, mesh.f):
        raise ValueError("Docking intersects the reference. Adjust the placement.")
    return v*1000, mesh.f


def painted(stage, target, selection, options, cancel):
    mesh = stage.assets[target.asset].mesh
    guide = mesh.array(0)*1000, mesh.array(3)
    seed = directional.patch(guide[0], guide[1][selection])
    for edit in options.get('strokes', ()):
        calibration.check(cancel)
        selection = painting.changed_faces(guide, selection, edit)
        if not len(selection):
            raise ValueError("The last stroke erased the footprint.")
    p = membrane_faces.preview(stage.document, stage.resources, target.checkpoint, selection, cancel.handle)
    return p, dict(paint=dict(seed=seed, faces=selection))


def supported(stage, draft, options, cancel):
    row = fill.previous(stage.document.guiding_surface, draft.target.checkpoint)
    if options.get("fill"):
        row = fill.request(stage, draft.target.checkpoint, options["fill"], cancel)
    if row.id != draft.target.checkpoint:
        target = replace(draft.target, checkpoint=row.id, asset=row.stage.asset, revision=row.stage.revision)
        return replace(draft, target=target, result=())
    return draft


def outline(stage, draft, reference, options, cancel):
    draft = supported(stage, draft, options, cancel)
    if options.get('projection'):
        mesh = stage.assets[draft.target.asset].mesh
        guide = mesh.array(0)*1000, mesh.array(3)
        ids = directional.selection(guide, reference, **options['projection'])
        return painted(stage, draft.target, ids, options, cancel)
    preview = selected_outline(stage, draft, options.get('saved'), cancel)
    if options.get('wholeFaces'):
        ids = np.unique(triangle_material.arrays(preview.mesh)[0][1:])
        return painted(stage, draft.target, ids, options, cancel)
    if options.get("strokes"):
        raise ValueError("Switch to guide faces before editing the outline.")
    return preview, {}


def selected_outline(stage, draft, saved, cancel):
    if saved:
        return transaction.saved(stage, draft.target, saved)
    if not draft.result:
        draft = review.preview(stage.document, stage.resources, draft, cancel)
    return transaction.automatic(draft)


def region(stage, draft, opts, cancel):
    ref = reference(stage.engine, draft)
    preview, edits = outline(stage, draft, ref, opts, cancel)
    state = calibration.footprint(stage.document, stage.resources, preview, ref, cancel)
    if igl.facet_components(state['regions'][0][1])[0] != 1:
        raise ValueError("A single connected footprint is required.")
    return dict(state, recovered=stage.recovered, **edits)


def elevate(state, opts):
    fitted = geometry.fit_region(state, 0, opts.get('soften', False))
    params = dict(smooth=1., handles=[]) | opts.get('elevation', {})
    return geometry.elevate(fitted, geometry.bind_handles(fitted, params))


def choose(stage, state, opts, cancel):
    config = opts.get('construction', {})
    if opts.get('preset'):
        mode, index = opts['preset']
        row = next((r for r in state['pool'] if (r.mode, r.index) == (mode, index)), None)
        if not row:
            raise ValueError("Choose a compatible preset from the current shortlist.")
        data = calibration.material(state, row, **config)
    else:
        data, errors = calibration.recommend(state, cancel, **config)
        state = dict(state, warnings=[*state['warnings'], *errors])
    if opts.get('clearance', True):
        data = clearance.repair(stage, state, data, cancel)
    return dict(state, material=data)


def shape(options):
    values = dict(options.get('morphology', {}))
    bands = tuple(Band(**b) for b in values.pop('bands', ()))
    return Morphology(**values, bands=bands)


def attach(state, options):
    if options.get('directions', {}).get('pairs'):
        field = membrane_attachments.prepare(state, options['directions'])
        preview = state['preview']
        state = dict(state, preview=replace(preview, surface=replace(preview.surface, attachments=field)))
    return state


def create(stage, state, draft, options, cancel):
    key = transaction.install(stage, state['preview'], draft.name, state['material'],
                              shape(options), draft.mirror)
    item = transaction.evaluate(stage, key, cancel)
    mesh = stage.assets[item.result.asset].mesh
    shell = mesh.array(0)*1000, mesh.array(3)
    if quality.crossings(*shell) or igl.doublearea(*shell).min() <= 1e-10 or quality.volume(*shell) <= 0:
        raise ValueError("The customized Tissue shell folds or collapses. Reduce its shape controls.")
    return dict(state, key=key, shell=shell)


def validate(stage, state, cancel):
    issues = audit.penetrations(stage, state['key'], cancel)
    if issues:
        names = ', '.join(row['names'][0] for row in issues)
        raise ValueError("Tissue penetrates earlier support. Revise elevation near " + names)
    support = state['preview'].surface.support_layer
    before = stage.document.guiding_surface.orphans
    output = audit.publish_guide(stage, support, cancel)
    if any(row not in before for row in stage.document.guiding_surface.orphans):
        raise ValueError("The change would detach later work. Review the affected checkpoint first.")
    calibration.check(cancel)
    return dict(state, accepted=True, guide=output.mesh)


STEPS = ('footprint', 'elevation', 'rank', 'inflation', 'directions', 'customize', 'review')
INPUTS = (('fill', 'saved', 'projection', 'strokes', 'wholeFaces'), ('elevation', 'soften'), ('reduce',),
          ('preset', 'construction', 'clearance'), ('directions',), ('morphology',), ())


def advance(i, stage, state, draft, opts, cancel):
    calibration.check(cancel)
    if i == 0:
        return region(stage, draft, opts, cancel)
    if i == 1:
        return elevate(state, opts)
    if i == 2:
        return calibration.rank(stage.engine, state, cancel, opts.get('reduce', True))
    if i == 3:
        return choose(stage, state, opts, cancel)
    if i == 4:
        return attach(state, opts)
    if i == 5:
        return create(stage, state, draft, opts, cancel)
    return validate(stage, state, cancel)


def calculate(stage, draft, options, stop, previous, cancel):
    history, state, reuse = [], {}, True
    for i in range(STEPS.index(stop)+1):
        signature = {k: options.get(k) for k in INPUTS[i]}
        reuse = reuse and i < len(previous) and previous[i][0] == signature
        if reuse:
            _, state, stage = previous[i]
        else:
            stage = stage.fork()
            state = advance(i, stage, state, draft, options, cancel)
        history.append((signature, state, stage))
    return history
