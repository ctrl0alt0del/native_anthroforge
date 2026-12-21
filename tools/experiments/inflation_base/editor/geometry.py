"""One indexed membrane from the chosen material region, all distances in mm."""
import igl
import numpy as np
from base_filters import DepthField
from chart import norm, unit, validate_footprint
from depth import Source, seed
from quality import crossings, shell, volume
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from . import directional, refit, rim
from .placement import number, vector


def incident(a, f):
    chosen = np.empty(len(a), dtype=int)
    for face in np.argsort(igl.doublearea(a, f), kind='stable'):
        chosen[f[face]] = face
    return chosen


def frames(a, f, ids):
    p, q, r = a[f[ids]].transpose(1, 0, 2)
    z = np.cross(q-p, r-p)
    if np.any(norm(z) < 1e-10):
        raise ValueError('Degenerate material triangle.')
    x, n = unit(q-p), unit(z)
    return np.stack((x, np.cross(n, x), n), axis=2), np.sqrt(norm(z)*.5)[:, None]


def local(a, f, b, d):
    ids = incident(a, f)
    rot, scale = frames(a, f, ids)
    inv = rot.transpose(0, 2, 1)
    return dict(triangles=ids, delta=(inv @ ((b-a)/scale)[:, :, None])[:, :, 0],
                direction=(inv @ d[:, :, None])[:, :, 0])


def restore(a, f, data):
    rot, scale = frames(a, f, data['triangles'])
    b = a + scale*(rot @ data['delta'][:, :, None])[:, :, 0]
    d = unit((rot @ data['direction'][:, :, None])[:, :, 0])
    return dict(a=a, f=f, b=b, direction=d)


def fit_region(state, index, soften=False):
    if not 0 <= index < len(state['regions']) or state['regions'][index] is None:
        raise ValueError('Select a valid region.')
    a, f = state['regions'][index]
    validate_footprint(a, f)
    model = refit.fit(a, f, state['reference'], state.get('paint', {}).get('seed'))
    source = Source(*state['reference'])
    if soften and 'paint' in state:
        model = directional.soften(model, f, source)
    chart = model.chart
    raw = dict(a=a, b=model.base, f=f, direction=model.direction, origin=chart.origin,
               axis=chart.axis, divergence=chart.divergence)
    adjusted, report = rim.correct(raw, model.spans, source)
    return dict(state, raw=raw, adjusted=adjusted, rimReview=report,
                region=index, spans=model.spans)


def edge_graph(a, f):
    i, j = igl.edges(f).T
    return csr_matrix((norm(a[i]-a[j]), (i, j)), shape=(len(a), len(a)))


def falloff(distance, radius):
    t = np.clip(1-distance/radius, 0., 1.)
    return t*t*(3-2*t)


def weights(a, f, center, radius):
    dist = dijkstra(edge_graph(a, f), directed=False, indices=center, limit=radius)
    return falloff(dist, radius)


def handles(a, f, b, edits):
    rot, _ = frames(a, f, incident(a, f))
    moved = b.copy()
    for edit in edits:
        center = int(edit['index'])
        if not 0 <= center < len(a):
            raise ValueError('Handle no longer belongs to the footprint.')
        factors = weights(a, f, center, number(edit['radius'], 1, 300))
        motion = rot[center] @ vector(edit['delta'], 100)
        moved += factors[:, None]*motion
    return moved


def bind_handles(state, options):
    if not options.get('seedHandles'):
        return options
    src, tri = state['paint']['seed']
    a, f = state['raw']['a'], state['raw']['f']
    mapping = {tuple(point): i for i, point in enumerate(a)}
    before = frames(src, tri, incident(src, tri))[0]
    after = frames(a, f, incident(a, f))[0]
    edits = []
    for edit in options['seedHandles']:
        i = seed_index(edit, len(src))
        j = mapping.get(tuple(src[i]))
        if j is not None:
            edits.append(dict(edit, index=j, delta=after[j].T @ (before[i] @ edit['delta'])))
    return dict(options, handles=edits, seedHandles=[])


def seed_index(edit, size):
    index = edit['index']
    if type(index) is not int or not 0 <= index < size:
        raise ValueError('Handle no longer belongs to the projected footprint.')
    return index


def elevate(state, options):
    enabled = options.get('repairRim', state.get('elevation', {}).get('repairRim', True))
    field = DepthField(state['adjusted'] if enabled else state['raw'])
    scale = number(options['smooth'], 0, 4)
    b = field.move(field.smooth(scale, True))[0] if scale else field.b
    a, f = field.fit['a'], field.f
    b = handles(a, f, b, options['handles'])
    fit = dict(field.fit, b=b, direction=field.chart.rays(b))
    DepthField(fit)
    if crossings(b, f):
        raise ValueError('The base intersects itself. Reduce lift or enlarge the radius.')
    spans = seed(Source(*state['reference']), b, f, fit['direction'])
    shift = norm(b[field.rim]-state['raw']['b'][field.rim]).max()
    params = dict(options, repairRim=enabled)
    return dict(state, fit=fit, elevation=params, spans=spans, rimShift=float(shift))


def checked_surface(fit, h):
    b, d, f = fit['b'], fit['direction'], fit['f']
    if not np.isfinite(h).all() or h.min() <= 0:
        raise ValueError('Expected positive finite thickness.')
    top = b + d*h[:, None]
    surface = shell(b, top, f)
    if igl.doublearea(*surface).min() < 1e-10 or crossings(*surface) or volume(*surface) <= 0:
        raise ValueError('Invalid inflated shell. Reduce thickness or revise placement.')
    return top, surface
