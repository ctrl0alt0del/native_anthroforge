"""Boundary experiments on fixed 1x bases. Lengths below are in millimetres."""
import sys
from pathlib import Path

import numpy as np
from base_filters import DepthField
from base_study import Creases, p95
from chart import face_vectors, norm
from preset_bank import FLOOR_MM, Sheet
from preset_geometry import PRIMARY
from preset_study import geometry, read_case
from quality import crossings, shell, volume
from study import write_table

DELTOID = 'g2-FMA34682'


def load(root, key):
    fit, target = read_case(root/'six-batch', key)
    with np.load(root/'base-study'/(key+'.npz')) as trial:
        b, c = trial['pinned-1_base'], trial['pinned-1_top']
    return dict(fit, b=b), target, norm(c-b)


def fade(t):
    s = np.clip(t, 0., 1.)
    return s*s*(3-2*s)


class Profiles:
    def __init__(self, fit, heights):
        self.field = DepthField(fit)
        self.h = heights
        sheet = Sheet(fit)
        self.x = sheet.distance / sheet.radius
        self.radius = sheet.radius*1000
        np.testing.assert_allclose(heights[self.field.rim], FLOOR_MM, atol=1e-9)

    def fair(self, heights, width, strength):
        free = (self.x > 0) & (self.x < width)
        values = self.field.filter_values(heights, strength, free)
        values[free] = np.maximum(values[free], FLOOR_MM)
        np.testing.assert_array_equal(values[~free], heights[~free])
        return values

    def variants(self):
        yield 'reference', self.h
        for width in (.15, .3, .5):
            yield f'taper-{width}', FLOOR_MM + (self.h-FLOOR_MM)*fade(self.x/width)
        raised = self.h + (2-FLOOR_MM)*(1-fade(self.x/.3))
        yield 'raised', raised
        for width in (.25, .5):
            for strength in (.5, 1.):
                yield f'fair-{width}-{strength}', self.fair(self.h, width, strength)
        yield 'raised-fair', self.fair(raised, .5, 1.)


def shell_metrics(profiles, target, h):
    field = profiles.field
    c = field.b + field.d*h[:, None]
    field.validate(c)
    change = volume(*shell(field.b, c, field.f))/volume(*target)-1
    return dict(**Creases(field.f).measure(c), **geometry(target, field.fit, h),
                volume_pct=round(100*change, 3), rim_mm=round(float(h[field.rim].mean()), 4),
                floor_inside=int(sum((profiles.x > 0) & (h <= FLOOR_MM))),
                shift95=p95(h-profiles.h), radius=round(profiles.radius, 5))


def patch_metrics(profiles, width):
    field = profiles.field
    a, f = field.fit['a'], field.f
    c = field.b + field.d*profiles.h[:, None]
    p = a + (c-a)*fade(profiles.x/width)[:, None]
    np.testing.assert_array_equal(p[field.rim], a[field.rim])
    turn = (face_vectors(a, f)*face_vectors(p, f)).sum(axis=1)
    return dict(width=width, moved95=p95(norm(p-c)), turned=int(sum(turn <= 0)),
                crossings=crossings(p, f), **Creases(f).measure(p))


def run(root):
    out = root/'falloff'
    out.mkdir(exist_ok=True)
    results, patches = [], []
    for key in PRIMARY:
        fit, target, heights = load(root, key)
        profiles = Profiles(fit, heights)
        for name, h in profiles.variants():
            results.append(dict(case=key, method=name, **shell_metrics(profiles, target, h)))
        for width in (.15, .3, .5, 1.):
            patches.append(dict(case=key, **patch_metrics(profiles, width)))
    write_table(out/'shells.csv', results)
    write_table(out/'patches.csv', patches)


if __name__ == '__main__':
    run(Path(sys.argv[1]))
