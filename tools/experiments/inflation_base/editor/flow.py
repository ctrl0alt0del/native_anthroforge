"""State transitions on one private, immutable checkpoint set."""
import json
from collections import OrderedDict
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

import numpy as np
from anthroforge.application.mesh_fit import checkpoint
from part_inventory import sources
from review import encode
from six_batch import CODES, SAVED, inspect, stages

from . import geometry, inflation, painting, placement, recipe, support
from .morphology import MAX_REGIONS


def saved_layers(session, layers):
    numbers = {row['id']: row['number'] for row in layers}
    objects = {o.name: o for o in session.document.objects}
    for code, name in SAVED.items():
        obj = objects.get('Right '+name)
        if obj and obj.support_layer in numbers:
            yield code, numbers[obj.support_layer]


def catalogue(atlas, saved):
    for entry in sources(atlas):
        key = entry['ID']
        if not (atlas/'stl'/(key+'.stl')).is_file():
            continue
        code = int(key[3:]) if key.startswith('FMA') else 0
        pose = code if code in CODES else None
        layer = 2 if pose is None else min(stages(code))
        if code in (34680, 34682, 34684, 32547):
            layer = 2
        yield dict(id=key, name=entry['Source'], region=entry['Region'], pose=pose,
                   layer=saved.get(code, layer), saved=saved.get(code))


def serial(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def dumps(data):
    return json.dumps(data, default=serial, allow_nan=False, separators=(',', ':')).encode()


def packet(pair):
    v, f = pair
    return dict(v=encode(v), f=encode(f), faces=len(f))


def diagnostics(state):
    if 'draft' in state:
        yield 'filled', state['draft'].rig.filled
    if 'reviews' in state:
        yield 'reviews', state['reviews']
    if 'spans' in state:
        spans = state.get('observed', state['spans'])
        yield 'rimShift', state['rimShift']
        yield 'rays', dict(total=len(spans.valid), seen=int(sum(spans.valid)),
                           multiple=int(sum(spans.count > 2)), gaps=int(sum(spans.gaps > 1.)))
    if 'source' in state:
        yield 'parts', state['source'].counts
        yield 'removed', state['source'].removed


def meshes(s):
    names = 'reference rigid guide originalGuide bridge surface final first'
    for name in names.split():
        if name in s:
            yield name, packet(s[name])
    if 'fit' in s:
        fit = s['fit']
        yield 'foot', packet((fit['a'], fit['f']))
        yield 'base', packet((fit['b'], fit['f']))
    if 'regions' in s and 'fit' not in s:
        for i, item in enumerate(s['regions']):
            if item:
                yield f'region{i}', packet(item)


def package(s, stage, token):
    names = ('info part nodes lines pose outline region elevation bank intrinsic '
             'morphology metrics audit recipe fill addedMl paintInfo')
    meta = {k: s[k] for k in names.split() if k in s}
    if 'layer' in s:
        meta['layer'] = s['layer']['number']
    meta.update(stage_info(s, stage))
    if 'drift' in s:
        meta['drift'] = s['drift']
    return dict(token=token, stage=stage, meshes=dict(meshes(s)), **dict(diagnostics(s)), **meta)


def stage_info(s, stage):
    if stage == 1:
        return dict(labels=encode(s['source'].labels))
    if stage == 3 and 'paint' in s:
        return painting.display(s)
    if stage == 4:
        return dict(rimReview=s['rimReview'])
    if stage == 6:
        return dict(neutralTop=encode(inflation.live(s, {})), station=encode(s['station']))
    return {}


class Flow:
    def __init__(self, session, atlas):
        self.session, self.atlas = session, atlas
        self.layers = inspect(session)
        saved = dict(saved_layers(session, self.layers))
        self.library = {r['id']: r for r in catalogue(atlas, saved)}
        self.store = OrderedDict()

    def menu(self):
        return dict(layers=[r['label'] for r in self.layers], library=list(self.library.values()),
                    rimCorrection=True, faceTools=True, maxRegions=MAX_REGIONS,
                    fillSources=list(support.catalogue(self.session.document, self.layers)))

    def uploaded(self, p, body):
        info = dict(id='', name=p['name'][:140], layer=2, pose=None)
        if p.get('yUp') or p.get('units', 'mm') != 'mm':
            return info
        for entry in self.library.values():
            if entry['pose'] is None:
                continue
            path = self.atlas/'stl'/(entry['id']+'.stl')
            if path.stat().st_size == len(body) and path.read_bytes() == body:
                return dict(entry, name=info['name'], matched=True)
        return info

    def source(self, p, body):
        with TemporaryDirectory() as tmp:
            if body:
                suffix = Path(p['name']).suffix.lower()
                if suffix not in ('.stl', '.obj', '.ply'):
                    raise ValueError('Choose STL, OBJ or PLY.')
                path = Path(tmp)/('upload'+suffix)
                path.write_bytes(body)
                info = self.uploaded(p, body)
            else:
                info = self.library[p['id']]
                path = self.atlas/'stl'/(info['id']+'.stl')
            return placement.read(self.session, path, info, p)

    def restore(self, body):
        data = json.loads(body)
        if not isinstance(data, dict) or data.get('version') not in recipe.VERSIONS:
            raise ValueError('Select a VCP Studio .vcp.json recipe.')
        if data.get('stage') not in range(len(self.layers)):
            raise ValueError('Choose an existing guide checkpoint.')
        layer = self.layers[int(data['stage'])]
        key, extra = support.resolve(self.session, {}, layer, data.get('fill'))
        if extra and recipe.digest(extra['originalGuide']) != data.get('originalGuide'):
            raise ValueError('This fill needs its original checkpoint.')
        guide = checkpoint.surface(extra.get('resources', self.session.resources), key)
        return dict(recipe.reopen(data, layer, placement.mesh(guide)), **extra)

    def score(self, s, p):
        fit = geometry.elevate(s, p)
        ranked = inflation.search(self.session.engine, fit, p)
        defaults = dict(preset=ranked['bank']['winner'], rim=.1, detail=0, fair=.5)
        return inflation.preview(inflation.neutral(ranked, defaults), {})

    def base(self, s, p):
        fitted = geometry.fit_region(s, p['region'], p.get('soften', False))
        return geometry.elevate(fitted, geometry.bind_handles(fitted, p))

    def setup_steps(self):
        return {
            'place': (1, 2, lambda s, p: placement.place(self.session, s, p, self.layers)),
            'pose': (2, 2, lambda s, p: placement.place(self.session, s, p, self.layers)),
            'outline': ((2, 3), 3, lambda s, p: placement.outline(self.session, s, p)),
            'paintStart': ((2, 3), 3, painting.start),
            'paint': (3, 3, painting.edit),
            'base': (3, 4, self.base),
        }

    def steps(self):
        return {
            **self.setup_steps(),
            'edit': (4, 4, geometry.elevate),
            'score': (4, 5, self.score),
            'profile': (5, 5, lambda s, p: inflation.preview(inflation.neutral(s, p), {})),
            'customize': (5, 6, lambda s, p: inflation.preview(inflation.neutral(s, p), {})),
            'tune': (6, 6, inflation.preview),
            'audit': (6, 7, lambda s, p: recipe.audit(self.session, inflation.preview(s, p)))
        }

    def compute(self, op, token, p, body):
        if op == 'source':
            return 1, self.source(p, body)
        if op == 'restore':
            return 6, self.restore(body)
        if token not in self.store:
            raise ValueError('This draft expired. Open your recipe or select the mesh again.')
        step, state = self.store[token]
        expected, dest, operation = self.steps()[op]
        if step not in (expected if isinstance(expected, tuple) else (expected,)):
            raise ValueError('Return to the preceding step and recalculate.')
        self.store.move_to_end(token)
        return dest, operation(state, p)

    def execute(self, request, body):
        args = request.get('params', {})
        if request['op'] == 'live':
            step, state = self.store.get(request.get('token'), (None, None))
            if step != 6:
                raise ValueError('Reopen customization to preview this shape.')
            return dumps(dict(vertices=encode(inflation.live(state, args))))
        stage, state = self.compute(request['op'], request.get('token'), args, body)
        token = token_urlsafe(24)
        payload = dumps(package(state, stage, token))
        self.store[token] = (stage, state)
        while len(self.store) > 36:
            self.store.popitem(last=False)
        return payload
