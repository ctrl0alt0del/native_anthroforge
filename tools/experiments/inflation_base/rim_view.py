"""Cross-sections of one captured guide with experimentally displaced vertices."""
import json
import sys
from pathlib import Path

import igl
import numpy as np
from chart import norm
from falloff import DELTOID, load
from part_exports import records
from ray_view import orientation
from review import HERE, encode


def layout(fit, target):
    axes = orientation(target[0], fit['axis'])
    up, normal = np.asarray(axes['up']), np.asarray(axes['normal'])
    frame = np.stack((np.cross(up, normal), normal, up), axis=1)
    return lambda p: encode((p-fit['origin']) @ frame)


def variants(folder, transform):
    scores = {r['method']: r for r in records(folder/'shells.csv') if r['case'] == DELTOID}
    trials = {}
    with np.load(folder/'guide.npz') as arrays:
        for r in records(folder/'guide.csv'):
            key = r['method']
            if r['final'] != 'pass' or r['bones'] != '1':
                raise ValueError('Missing guide validation')
            trials[key] = dict(top=transform(arrays[key+'_top']), final=transform(arrays[key]),
                               first=transform(arrays[key+'_first']), scores=scores[key], audit=r)
    return trials


def bundle(root):
    fit, target, _ = load(root, DELTOID)
    transform = layout(fit, target)
    a, b, f = fit['a'], fit['b'], fit['f']
    rim = igl.boundary_loop(f)
    with np.load(root/'six-batch/g2/FMA34682.npz') as original:
        v, t = original['v'], original['t']
    nearest = igl.point_mesh_squared_distance(b[rim], v, t)[0]**.5
    gaps = norm(b[rim]-a[rim])
    print('Zero inflation, median and p95 in mm', np.percentile(gaps, [50, 95]),
          'nearest guide', np.percentile(nearest, [50, 95]))
    return dict(a=transform(a), b=transform(b), f=encode(f), v=transform(v), t=encode(t),
                rim=encode(igl.boundary_facets(f)[0]), gap=float(np.median(gaps)),
                trials=variants(root/'falloff', transform))


def viewer(root):
    text = (HERE/'rim_view.html').read_text(encoding='utf-8')
    scripts = [HERE/'slice.js', HERE/'rim_view.js']
    logic = '\n'.join(s.read_text(encoding='utf-8') for s in scripts)
    page = text.replace('LOGIC', logic).replace('PAYLOAD', json.dumps(bundle(root)))
    (root/'falloff/compare.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    viewer(Path(sys.argv[1]))
