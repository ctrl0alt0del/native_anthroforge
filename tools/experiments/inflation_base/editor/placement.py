"""Keep the reference, graph, pose and chosen checkpoint consistent throughout fitting."""
from dataclasses import replace

import igl
import numpy as np
from anthroforge.application.mesh_fit import checkpoint, controls, intake, placement, review
from anthroforge.application.mesh_fit.model import Draft, Mark, Pose, Surface, frozen
from scipy.spatial.transform import Rotation
from six_batch import CODES, SAVED, pose_points

from anthroforge.native.mesh import NativeCancellation

from . import directional, support


def mesh(surface):
    return surface.v*1000, surface.f


def number(value, lo, hi):
    x = float(value)
    if not np.isfinite(x) or not lo <= x <= hi:
        raise ValueError(f'Choose a value between {lo} and {hi}.')
    return x


def vector(value, limit):
    if len(value) != 3:
        raise ValueError('Expected three coordinates.')
    return np.array([number(x, -limit, limit) for x in value])


def read(session, path, info, params):
    units = {'mm': .001, 'cm': .01, 'm': 1.}[params.get('units', 'mm')]
    raw = intake.intake(session.engine, path, units, bool(params.get('yUp')))
    clean = intake.separate(session.engine, raw, range(len(raw.counts)))
    if sum(clean.counts) != len(raw.full.f):
        raise ValueError('Incomplete component separation.')
    return dict(info=info, source=clean, rawParts=len(raw.counts), reference=mesh(clean.full))


def component(session, state, p):
    src = state['source']
    part, repair = int(p['part']), bool(p.get('repair'))
    original = Surface.read(intake.selected(session.engine, src, part))
    cancel = NativeCancellation(session.engine)
    rig = controls.build(session.engine, src, (part,), repair, cancel.handle)
    return dict(state, part=part, rig=rig, original=original, repair=repair)


def orient(doc, state, mode):
    rig = state['rig']
    full = state['original']
    if mode not in ('atlas', 'atlasDock'):
        return rig, full
    code = state['info'].get('pose')
    if code not in CODES:
        raise ValueError('No pose map for this source. Use file coordinates or MCS docking.')
    work = replace(rig.surface, v=pose_points(doc, code, rig.surface.v))
    rig = replace(rig, surface=work, nodes=pose_points(doc, code, rig.nodes))
    return rig, replace(full, v=pose_points(doc, code, full.v))


def centered(rig, params):
    if 'target' not in params:
        return params
    p = dict(params)
    offset = vector(p.pop('target'), 5000) - rig.surface.v.mean(axis=0)*1000
    return dict(p, offset=offset.tolist(), nodes={})


def posed(guide, rig, p):
    pivot = rig.surface.v.mean(axis=0)
    offset = vector(p.get('offset', [0]*3), 5000)/1000
    angles = vector(p.get('angles', [0]*3), 360)
    rotation = Rotation.from_euler('xyz', angles, degrees=True).as_matrix()
    scale = number(p.get('scale', 1), .01, 100)
    pose = Pose(pivot, pivot+offset, np.zeros(3), rotation, scale)
    if p['mode'] in ('dock', 'atlasDock'):
        pose = placement.dock(guide, rig, pose)
    else:
        pose = replace(pose, docked=frozen(placement.placed(pose, rig.nodes)))
    for i, point in p.get('nodes', {}).items():
        pose = placement.adjust(guide, rig, pose, int(i), vector(point, 5000)/1000)
    return pose


def moved(full, rig, pose):
    v = placement.placed(pose, full.v)
    delta = pose.docked - placement.placed(pose, rig.nodes)
    if not np.any(delta):
        return dict(reference=(frozen(v*1000), full.f), drift=0.)
    displacement = controls.weights(full.v, full.f, rig.nodes) @ delta
    p95 = np.percentile(np.linalg.norm(displacement, axis=1), 95)*1000
    return dict(reference=(frozen((v+displacement)*1000), full.f), drift=float(p95),
                rigid=(frozen(v*1000), full.f))


def place(session, state, p, layers):
    index = int(p['layer'])
    if not 0 <= index < len(layers):
        raise ValueError('Choose an existing guide checkpoint.')
    layer = layers[index]
    key, extra = support.resolve(session, state, layer, p.get('fill'))
    guide = checkpoint.surface(extra.get('resources', session.resources), key)
    selected = component(session, state, p) if 'rig' not in state else state
    return positioned(selected, session.document, p, layer, key, guide, extra)


def positioned(selected, doc, p, layer, key, guide, extra):
    rig, full = orient(doc, selected, p['mode'])
    p = centered(rig, p)
    pose = posed(guide, rig, p)
    draft = Draft('preview', selected['info']['name'], key, selected['source'],
                  parts=(selected['part'],), rig=rig, pose=pose)
    keep = 'info source rawParts part rig original repair'.split()
    updated = {k: selected[k] for k in keep}
    updated.update(layer=layer, draft=draft, guide=mesh(guide), pose=p,
                   nodes=pose.docked*1000, lines=rig.lines, **extra)
    return dict(updated, **moved(full, rig, pose))


def marks(p):
    for entry in p.get('marks', []):
        if entry['kind'] not in ('add', 'remove', 'tip'):
            raise ValueError('Choose include, remove or tip.')
        point = tuple(vector(entry['point'], 5000)/1000.)
        yield Mark(entry['kind'], point, number(entry['radius'], 1, 100)/1000)


def saved_region(session, state):
    if state.get('fill'):
        raise ValueError('Clear fill to use a footprint from the original guide.')
    code = state['info'].get('pose')
    if code not in SAVED or state['part'] != 0:
        raise ValueError('This piece has no matching saved footprint.')
    items = session.document.objects
    obj = next(o for o in items if o.name == 'Right '+SAVED[code])
    if obj.support_layer != state['layer']['id']:
        raise ValueError('Select the original checkpoint for this saved footprint.')
    v, f = mesh(Surface.read(session.resources.meshes[obj.result.asset].mesh))
    area = round(float(igl.doublearea(v, f).sum()/200), 2)
    info = dict(area=area, warnings=[], error='')
    return dict(state, outline=dict(saved=True), reviews=[info], regions=[(v, f)])


def outline(session, state, p):
    if p.get('saved'):
        return saved_region(session, state)
    if 'axis' in p:
        return directional.outline(state, p)
    draft = replace(state['draft'], level=p['level'], marks=tuple(marks(p)))
    result = review.preview(session.document, state.get('resources', session.resources), draft,
                            NativeCancellation(session.engine))
    regions = [mesh(Surface.read(r.preview.mesh)) if r.preview else None for r in result.result]
    if not any(regions):
        raise ValueError('No valid clip. '+result.result[0].error)
    reports = [dict(area=round(r.region.area, 2), warnings=r.region.warnings,
                    error=r.error) for r in result.result]
    return dict(state, regions=regions, draft=result, outline=p, reviews=reports)
