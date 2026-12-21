"""Check the previous preset replay, fixed band endpoints and saved G2 outputs."""
import sys
from pathlib import Path

import igl
import numpy as np
from chart import norm
from falloff import DELTOID, Profiles, load
from part_exports import records
from preset_geometry import PRIMARY
from quality import crossings


def check_profiles(root, key, results):
    fit, target, h = load(root, key)
    profiles = Profiles(fit, h)
    scores = {r['method']: r for r in results if r['case'] == key}
    for name, level in profiles.variants():
        rim = 2. if name.startswith('raised') else .1
        np.testing.assert_allclose(level[profiles.field.rim], rim, atol=1e-9)
        outer = profiles.x >= .5
        np.testing.assert_allclose(level[outer], h[outer], atol=1e-9)
        if int(scores[name]['crossings']) or not np.all(np.isfinite(level)):
            raise ValueError('Invalid trial '+key+' '+name)
    old = records(root/'base-study/scores.csv')
    previous = next(r for r in old if r['case'] == key and r['method'] == 'pinned-1')
    for k in ('sharp', 'rim_sharp', 'p95', 'volume_pct'):
        np.testing.assert_equal(float(previous[k]), float(scores['reference'][k]))


def check_guides(folder, original, data):
    fit, _, h = load(folder.parent, DELTOID)
    profiles = dict(Profiles(fit, h).variants())
    for row in records(folder/'guide.csv'):
        name = row['method']
        top = fit['b'] + profiles[name][:, None]*fit['direction']
        np.testing.assert_allclose(data[name+'_top'], top, atol=1e-9, rtol=0)
        changed = norm(data[name]-original['v']) > 1e-5
        np.testing.assert_equal(changed.sum(), int(row['moved']))
        if row['final'] != 'pass' or row['bones'] != '1' or crossings(data[name], original['t']):
            raise ValueError('Guide validation failed for '+name)


def check(root):
    folder = root/'falloff'
    results = records(folder/'shells.csv')
    for key in PRIMARY:
        check_profiles(root, key, results)
    with np.load(root/'six-batch/g2/FMA34682.npz') as original:
        if not igl.is_edge_manifold(original['t'])[0] or len(igl.boundary_facets(original['t'])[0]):
            raise ValueError('Guide topology is open or nonmanifold')
        with np.load(folder/'guide.npz') as data:
            check_guides(folder, original, data)
    print('Verified previous fits, band endpoints and saved guides')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
