"""Portable prototype recipes bind samples to a specific guide, independent of the atlas."""
from hashlib import sha256

import igl
import numpy as np
from chart import validate_footprint
from preset_bank import Sheet
from rim_guide import Replay

from . import enclosure, support
from .definition import MAX_CONTRAST, Definition, relief
from .geometry import local, restore
from .inflation import preview
from .morphology import distances

LEGACY = 'anthroforge-vcp-study/1'
VERSION = 'anthroforge-vcp-study/2'
VERSIONS = (VERSION, LEGACY)


def digest(guide):
    v, f = guide
    key = sha256(v.astype('<f8').tobytes())
    key.update(f.astype('<i8').tobytes())
    return key.hexdigest()


def binding(guide, a):
    v, f = guide
    squared, ids, _ = igl.point_mesh_squared_distance(a, v, f)
    if squared.max() > 1.e-12:
        raise ValueError('The footprint is no longer on the selected checkpoint.')
    corners = v[f[ids]]
    exact = (corners == a[:, None, :]).all(2)
    if exact.any(1).all():
        return dict(parents=ids, weights=exact.astype(float))
    weights = igl.barycentric_coordinates(a, *corners.transpose(1, 0, 2))
    return dict(parents=ids, weights=weights)


def pack(s):
    fit = s['fit']
    a, f = fit['a'], fit['f']
    vectors = local(a, f, fit['b'], fit['direction'])
    extra = dict(fill=s['fill'], originalGuide=digest(s['originalGuide'])) if s.get('fill') else {}
    return dict(**extra, version=VERSION, units='mm', name=s['info']['name'],
                stage=s['layer']['number'],
                guide=digest(s['guide']), faces=f, **binding(s['guide'], a), **vectors,
                neutral=s['neutral'], station=s['station'], intrinsic=s['intrinsic'],
                contrast=s['definition'].contrast, mask=s['definition'].mask,
                morphology=s['morphology'], source=s['info'].get('id'), part=s.get('part', 0),
                graph=s['nodes'], lines=s['lines'], elevation=s.get('elevation'))


def array(value, shape, indices=False):
    values = np.asarray(value, dtype=np.int64 if indices else float)
    if values.shape != shape or not np.isfinite(values).all():
        raise ValueError('Invalid or missing recipe array.')
    return values


def indices(value, shape, count):
    if np.asarray(value).dtype.kind not in 'iu':
        raise ValueError('Material indices must be integers.')
    ids = array(value, shape, True)
    if not ids.size or ids.max() >= count or ids.min() < 0:
        raise ValueError('Invalid material index.')
    return ids


def vectors(data, f, n):
    triangles = indices(data['triangles'], (n,), len(f))
    if not np.any(f[triangles] == np.arange(n)[:, None], axis=1).all():
        raise ValueError('An elevation frame has lost its parent triangle.')
    direction = array(data['direction'], (n, 3))
    if not np.allclose(np.linalg.norm(direction, axis=1), 1., atol=1e-7, rtol=0):
        raise ValueError('Invalid inflation direction.')
    return dict(triangles=triangles, delta=array(data['delta'], (n, 3)), direction=direction)


def unpack(data, guide):
    v, t = guide
    n = len(data['parents'])
    if n < 3 or n > 100000 or digest(guide) != data['guide']:
        raise ValueError('This recipe needs its original checkpoint topology and positions.')
    parents = indices(data['parents'], (n,), len(t))
    weights = array(data['weights'], (n, 3))
    if weights.min() < -1e-6 or not np.allclose(weights.sum(1), 1., atol=1e-7, rtol=0):
        raise ValueError('Invalid material binding.')
    a = np.einsum('ij,ijk->ik', weights, v[t[parents]])
    f = indices(data['faces'], (len(data['faces']), 3), n)
    validate_footprint(a, f)
    return restore(a, f, vectors(data, f, n))


def graph(data):
    nodes = array(data['graph'], (len(data['graph']), 3))
    lines = [indices(path, (len(path),), len(nodes)) for path in data['lines']]
    return dict(nodes=nodes, lines=lines)


def definition(data, fit, height):
    if data['version'] == LEGACY:
        return Definition(fit, *relief(fit, height, Sheet(fit)))
    contrast = array(data['contrast'], height.shape)
    mask = array(data['mask'], height.shape)
    if np.any(abs(contrast) > MAX_CONTRAST) or np.any((mask < 0) | (mask > 1)):
        raise ValueError('Invalid definition weights.')
    if np.any(mask[igl.boundary_facets(fit['f'])[0]]):
        raise ValueError('Definition must preserve the rim.')
    return Definition(fit, contrast, mask)


def reopen(data, layer, guide):
    if data['version'] not in VERSIONS or data['units'] != 'mm':
        raise ValueError('Choose a VCP study recipe in mm.')
    fit = unpack(data, guide)
    n = len(fit['a'])
    height = array(data['neutral'], (n,))
    if np.any(height <= 0):
        raise ValueError('Expected positive neutral thickness.')
    info = dict(name=str(data['name']), id=data['source'])
    s = dict(info=info, layer=layer, guide=guide, fit=fit, part=data['part'],
             intrinsic=data['intrinsic'], neutral=height, distances=distances(fit),
             definition=definition(data, fit, height),
             station=array(data['station'], (n,)), elevation=data['elevation'],
             **graph(data))
    return preview(s, data['morphology'])


def measure(session, state):
    guide = dict(zip(('v', 't'), state['guide'], strict=True))
    replay = Replay(session, state['fit'], guide, state['layer']['number'], state.get('resources'))
    if not state.get('fill'):
        return replay.measure(state['top'])
    report, final, proposed = enclosure.measure(replay, state)
    report['contacts'] = support.protect(session, state, final)
    return report, final, proposed


def audit(session, state):
    report, final, proposed = measure(session, state)
    if report['final'] != 'pass' or not report['bones']:
        raise ValueError('Guide did not pass its full audit.')
    data = pack(state)
    recovered = unpack(data, state['guide'])
    for key in ('a', 'b', 'direction'):
        np.testing.assert_allclose(recovered[key], state['fit'][key], atol=1e-7, rtol=0)
    faces = state['guide'][1]
    return dict(state, final=(final, faces), first=(proposed, faces),
                audit=report, recipe=data)
