"""Reusable material fields and independent edits for a single reconstructed VCP."""
from functools import lru_cache, partial

import numpy as np
from scipy.sparse.csgraph import dijkstra

from .geometry import edge_graph, falloff
from .placement import number

MAX_REGIONS = 32


def distances(fit):
    graph = edge_graph(fit['a'], fit['f'])
    return lru_cache(maxsize=MAX_REGIONS)(partial(dijkstra, graph, directed=False))


def canonical(p):
    if not isinstance(p, dict):
        raise ValueError('Expected morphology settings.')
    settings = p.copy()
    center = number(settings.pop('center', .5), 0, 1)
    amount = number(settings.pop('region', 0), -.7, .7)
    if 'regions' not in settings and (amount or center != .5):
        settings['regions'] = [dict(center=center, strength=amount, width=.13)]
    return settings


def influence(state, row):
    if not isinstance(row, dict):
        raise ValueError('Expected regional controls.')
    strength = number(row['strength'], -.7, .7)
    if 'index' in row:
        index = row['index']
        if type(index) is not int or not 0 <= index < len(state['neutral']):
            raise ValueError('Select a vertex on this VCP.')
        radius = number(row['radius'], 1, 300)
        return strength*falloff(state['distances'](indices=index), radius)
    center = number(row['center'], 0, 1)
    width = number(row['width'], .01, .5)
    return strength*np.exp(-.5*((state['station']-center)/width)**2)


def regional(state, regions):
    if not isinstance(regions, list) or len(regions) > MAX_REGIONS:
        raise ValueError(f'Use at most {MAX_REGIONS} regions.')
    if not regions:
        return 0.
    response = sum(influence(state, row) for row in regions)
    if np.max(np.abs(response)) > 1.5:
        raise ValueError('Regions overlap too strongly. Reduce strength or spread them apart.')
    return response


def customize(state, params):
    p = canonical(params)
    gain = number(p.get('gain', 1), .1, 2)
    fullness = number(p.get('full', 0), -.7, .7)
    peak = number(p.get('peak', 0), -.7, .7)
    length = number(p.get('length', 1), .5, 1.5)
    definition = number(p.get('definition', 0), 0, 1)
    x = 2*state['station']-1
    belly = (1-x*x).clip(0, 1)
    shape = fullness*belly + peak*x + (length-1)*4*belly*(1-belly)
    local = regional(state, p.get('regions', []))
    h = state['neutral']*gain*np.exp(shape+local)
    return state['definition'].apply(h, definition) if definition else h
